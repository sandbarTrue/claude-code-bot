import asyncio
import json
import re
import time
from typing import Dict, Optional

from lark_oapi.event.callback.model.p2_card_action_trigger import CallBackAction

from app.biz.lark_message_parsers.base_parser import BaseMessageParser, is_at_bot
from app.biz.lark_message_parsers.file_parser import FileMessageParser
from app.biz.lark_message_parsers.image_parser import ImageMessageParser
from app.biz.lark_message_parsers.rich_text_parser import RichTextMessageParser
from app.biz.lark_message_parsers.text_parser import TextMessageParser
from app.client.agent_client.models import AgentQueryRequest, ToolDisplayMode
from app.client.agent_client_facade import agent_client
from app.client.lark_http_api import (
    create_cardkit_card,
    send_interactive_card,
    send_interactive_card_async,
    send_text_message,
    update_cardkit_card,
)
from app.config import settings
from app.handler.card_action_handler import *
from app.handler.command_handler import *
from app.handler.command_handler import (
    _build_breadcrumb,
    _calculate_relative_depth,
    _find_base_path,
)
from app.models.claude_models import ResponseType
from app.models.lark_models import (
    ChatType,
    LarkMessage,
    MessageType,
    ParsedMessage,
    ResourceType,
)
from app.services.card_action_strategies import CardActionContext, CardActionRegistry
from app.services.run_execution_card import RunExecutionCard
from app.services.chat_output_notifier import chat_output_notifier
from app.services.session_manager import context_variable
from app.services.system_command_strategies import (
    SystemCommandContext,
    SystemCommandRegistry,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


def _format_compact_number(value: float, precision: int = 1) -> str:
    text = f"{value:.{precision}f}".rstrip("0").rstrip(".")
    return text


def _format_token_count(total_tokens: int) -> str:
    if total_tokens < 10000:
        return f"{total_tokens}tokens"
    if total_tokens < 1_000_000:
        return f"{_format_compact_number(total_tokens / 10000)}w tokens"
    return f"{_format_compact_number(total_tokens / 1_000_000)}m tokens"


def _format_duration_ms(duration_ms: int) -> str:
    if duration_ms < 1000:
        return f"{duration_ms}ms"
    duration_seconds = duration_ms / 1000
    if duration_seconds < 60:
        return f"{_format_compact_number(duration_seconds)}s"
    duration_minutes = duration_seconds / 60
    if duration_minutes < 60:
        return f"{_format_compact_number(duration_minutes)}min"
    duration_hours = duration_minutes / 60
    return f"{_format_compact_number(duration_hours)}h"


def _parse_model_from_content(content: str) -> tuple[str | None, str]:
    """
    从消息内容中解析模型指令

    支持格式:
    - @model:opus 你的问题
    - @model:sonnet 你的问题
    - @model:haiku 你的问题
    - @model:claude-opus-4-1-20250805 你的问题

    Args:
        content: 原始消息内容

    Returns:
        (model, cleaned_content): 模型名称和清理后的内容
            - model: 模型名称（如 "opus", "sonnet", "haiku" 或完整模型名），如果没有指定则为 None
            - cleaned_content: 移除模型指令后的内容
    """
    # 匹配格式: @model:opus, @model:sonnet, @model:haiku, @model:claude-xxx
    # 使用 \s* 而不是 \s+ 来支持只有模型指令没有后续内容的情况
    pattern = r'^@model:(opus|sonnet|haiku|claude-[a-z0-9-]+)\s*'
    match = re.match(pattern, content, re.IGNORECASE)

    if match:
        model = match.group(1).lower()
        cleaned_content = content[match.end():].strip()
        logger.info(f"从消息中解析出模型指令: {model}")
        return model, cleaned_content

    return None, content


async def _forward_to_agent(chat_id: str, user_id, content: str, is_group_chat: bool = False):
    """转发消息到 AgentClient（事件流）"""
    try:
        logger.info(f"等待Agent完整响应 - chat : {chat_id}, 群聊: {is_group_chat}")

        await agent_client.ensure_chat_session(chat_id)

        # 解析模型指令
        model, cleaned_content = _parse_model_from_content(content)

        # 如果指定了模型，在消息中显示确认
        if model:
            model_display_name = model.upper()
            model_emoji = {
                "opus": "🚀",
                "sonnet": "⚡",
                "haiku": "🔥"
            }.get(model.lower(), "🤖")

            send_text_message(
                chat_id,
                f"{model_emoji} **使用模型: {model_display_name}**",
                markdown=True
            )

        # Run 执行卡（多段：遇到 text/thinking 则冻结，后续工具新开卡）
        run_card: Optional[RunExecutionCard] = None
        run_card_sequence: int = 0
        run_card_id: Optional[str] = None
        run_card_bound_epoch: int = chat_output_notifier.get_epoch(chat_id=chat_id)
        run_card_warned_create_fail: bool = False
        run_card_warned_update_fail: bool = False
        tool_start_times: Dict[str, float] = {}

        metrics_duration_ms = None
        metrics_total_tokens = None

        # 用于“回滚”卡片最后一条 text：确保最终答复不留在卡片里
        last_card_text_key: Optional[str] = None
        last_card_text_payload: Optional[str] = None
        last_card_text_markdown: Optional[bool] = None

        async def _update_run_card(*, status: str):
            nonlocal run_card_sequence, run_card_warned_update_fail
            if (run_card is None) or (run_card_id is None):
                return

            run_card_sequence += 1
            # CardKit v1 update 的 uuid 更像“幂等/去重键”，复用可能触发 200770。
            # 因此这里每次更新都生成一个新的 uuid。
            update_uuid = f"{int(time.time() * 1000)}-{__import__('uuid').uuid4()}"
            await update_cardkit_card(
                card_id=run_card_id,
                uuid=update_uuid,
                sequence=run_card_sequence,
                card_content=run_card.build_card(status=status),
            )

        async for event in agent_client.stream_query(
            AgentQueryRequest(
                chat_id=chat_id,
                user_id=user_id,
                input_text=cleaned_content,  # 使用清理后的内容（移除了 @model:xxx 前缀）
                model=model  # 传递解析出的模型参数
            )
        ):
            if event.kind == "metrics":
                metrics_duration_ms = getattr(event, "duration_ms", None)
                metrics_total_tokens = getattr(event, "total_tokens", None)
                if run_card and metrics_duration_ms is not None and metrics_total_tokens is not None:
                    run_card.set_metrics(total_tokens=metrics_total_tokens, duration_ms=metrics_duration_ms)
                continue

            if event.kind == "text":
                text = getattr(event, "text", "")
                markdown = getattr(event, "markdown", True)

                # 若已创建 run card：文本写入卡片（避免割裂）；否则仍按原逻辑发普通消息
                if run_card is not None:
                    # 若已经有新的 bot 输出，则不再往旧卡追加，避免“上面继续动、下面没响应”
                    if chat_output_notifier.get_epoch(chat_id=chat_id) != run_card_bound_epoch:
                        continue

                    last_card_text_key = run_card.append_text_chunk(text)
                    last_card_text_payload = text
                    last_card_text_markdown = markdown
                    if run_card_id:
                        await _update_run_card(status="running")
                else:
                    send_text_message(chat_id, text, markdown=markdown)

                continue

            # thinking：若已创建 run card，则写入卡片；否则忽略（保持原行为：不额外刷屏）
            if event.kind == "thinking":
                if run_card is not None:
                    # 若已经有新的 bot 输出，则不再往旧卡追加
                    if chat_output_notifier.get_epoch(chat_id=chat_id) != run_card_bound_epoch:
                        continue

                    run_card.append_thinking(getattr(event, "thinking", ""))
                    if run_card_id:
                        await _update_run_card(status="running")
                else:
                    send_text_message(chat_id, getattr(event, "thinking", ""), markdown=getattr(event, "thinking", ""))

            if event.kind in ("tool_call", "tool_result"):
                # 若 run card 已创建，但期间 bot 又向 chat 发送了任何新消息，则封板旧卡并新开一张
                current_epoch = chat_output_notifier.get_epoch(chat_id=chat_id)
                if (run_card_id is not None) and (current_epoch != run_card_bound_epoch):
                    #  封板旧卡
                    await _update_run_card(status="success")

                    # 滚动到新卡（空白开始）
                    run_card = None
                    run_card_id = None
                    run_card_sequence = 0
                    tool_start_times = {}
                    run_card_bound_epoch = current_epoch

                display_hint = getattr(event, "display_hint", None)
                if (
                    display_hint
                    and getattr(display_hint, "mode", None) == ToolDisplayMode.silent
                ):
                    continue

                # 确保 Run 卡已发送（首次工具事件触发发送）
                if run_card is None:
                    run_card = RunExecutionCard(user_id=str(user_id))
                    run_card_bound_epoch = chat_output_notifier.get_epoch(chat_id=chat_id)

                    # CardKit v1 全量更新所需 sequence（uuid 每次 update 生成，避免复用触发 200770）
                    run_card_sequence = 0

                    # 创建 CardKit 卡片实体，获取 card_id（后续 update 需要）
                    run_card_id = await create_cardkit_card(
                        card_content=run_card.build_card(status="running")
                    )

                    # 发送交互式卡片卡片消息
                    send_interactive_card(
                        chat_id,
                        {
                            "type": "card",
                            "data": {
                                "card_id": run_card_id,
                            },
                        },
                        False
                    )

                if event.kind == "tool_call":
                    tool_name = getattr(event, "tool_name", "")
                    tool_call_id = getattr(event, "tool_call_id", "")
                    tool_input = getattr(event, "tool_input", {})

                    tool_start_times[tool_call_id] = time.time()

                    run_card.upsert_tool_start(
                        tool_name=tool_name,
                        tool_call_id=tool_call_id,
                        tool_input=tool_input,
                    )
                    await _update_run_card(status="running")

                else:
                    tool_call_id = getattr(event, "tool_call_id", "")
                    tool_name = getattr(event, "tool_name", "未知工具")
                    result_content = getattr(event, "content", None) or "无输出内容"
                    is_error = bool(getattr(event, "is_error", False))

                    start = tool_start_times.get(tool_call_id)
                    elapsed_ms = None
                    if start:
                        elapsed_ms = int((time.time() - start) * 1000)

                    run_card.upsert_tool_result(
                        tool_name=tool_name,
                        tool_call_id=tool_call_id,
                        content=str(result_content),
                        is_error=is_error,
                        elapsed_ms=elapsed_ms,
                    )
                    await _update_run_card(status="running")

                continue

            if event.kind == "error":
                send_text_message(
                    chat_id, getattr(event, "message", "❌ 处理请求时出现错误")
                )

        # stream 结束：如有 Run 卡，则回滚卡片最后一条 text、写入 metrics 并更新最终状态；最后一条 text 作为独立消息发送
        if run_card:
            if last_card_text_key:
                run_card.pop_last_text_event(key=last_card_text_key)

            run_card.set_metrics(total_tokens=metrics_total_tokens, duration_ms=metrics_duration_ms)
            final_status = "success" if run_card.total_tool_fail_count == 0 else "partial_fail"
            await _update_run_card(status=final_status)
            send_text_message(
                chat_id,
                last_card_text_payload,
                markdown=True,
                mention_user_id=user_id,
            )

    except Exception as e:
        logger.error(f"转发到Agent失败: {e}", exc_info=True)
        send_text_message(chat_id, "❌ 处理请求时出现错误")


class MessageService:
    """消息处理服务"""

    def __init__(self):
        # 注册不同类型的消息解析器
        self.parsers: Dict[str, BaseMessageParser] = {
            MessageType.TEXT.value: TextMessageParser(),
            MessageType.FILE.value: FileMessageParser(),
            MessageType.IMAGE.value: ImageMessageParser(),
            MessageType.RICH_TEXT.value: RichTextMessageParser(),
        }
        # 群聊处理配置
        self.group_chat_config = settings.GROUP_CHAT_CONFIG
        # 初始化系统命令注册表
        self.command_registry = SystemCommandRegistry(
            content_parser=self.parsers.get(MessageType.TEXT.value)
        )
        # 初始化卡片动作注册表
        self.card_action_registry = CardActionRegistry()


    async def process_user_message(self, message: LarkMessage):
        """处理用户消息 - 支持多种消息类型"""
        try:
            user_id = message.user_id
            chat_id = message.chat_id
            chat_type = message.chat_type
            context_variable.set(user_id, chat_id)

            # 根据会话类型应用不同的处理策略
            if chat_type == ChatType.GROUP and not await self._should_process_group_message(
                message
            ):
                return
            elif chat_type == ChatType.P2P:
                # P2P消息正常处理
                logger.info(f"处理P2P消息 - Chat: {chat_id}, User: {user_id}")
            else:
                # 未知类型，默认处理
                logger.warning(
                    f"未知会话类型，默认处理 - Chat: {chat_id}, Type: {chat_type}"
                )

            await agent_client.ensure_chat_session(chat_id)

            """解析消息内容"""
            parser = self.parsers.get(message.message_type)
            if not parser:
                logger.error(f"未注册消息解析器 - 消息类型: {message.message_type}")
                return ParsedMessage(
                    parse_success=False,
                    error_message=f"未注册消息解析器 - 消息类型: {message.message_type}",
                )

            # 解析消息内容
            parsed_message = await parser.parse(message)

            if not parsed_message.parse_success:
                logger.warning(
                    f"消息解析失败 - User: {user_id}, Error: {parsed_message.error_message}"
                )
                send_text_message(chat_id, f"⚠️ {parsed_message.error_message}")
                return
            logger.info(
                f"处理用户消息 - User: {user_id}, Original Type: {message.message_type},\n "
                f"\t Row Text: "
                f"\t \t {message.content_json_str}\n "
                f"\t Rendered Content: "
                f"\t \t {parsed_message.render_text}"
            )

            # 检查是否为命令消息
            if parsed_message.render_text.startswith("/"):
                await self._handle_command(chat_id, parsed_message.render_text, user_id)
                return
            # 转发到Claude Code Agent处理，传递群聊标识
            is_group_chat = chat_type == ChatType.GROUP
            await _forward_to_agent(
                chat_id,
                user_id,
                parsed_message.render_text,
                is_group_chat=is_group_chat,
            )

        except Exception as e:
            logger.error(f"处理用户消息失败: {e}", exc_info=True)
            send_text_message(message.chat_id, "❌ 处理消息时出现错误，请稍后重试")

    async def _should_process_group_message(self, message: LarkMessage) -> bool:
        """判断是否应该处理群聊消息"""
        content = json.loads(message.content_json_str)
        if content.get("text", "").startswith("/"):
            #  命令消息默认支持
            return True
        # 检查配置
        if self.group_chat_config.get("ignore_group_messages"):
            logger.info(f"配置为忽略所有群消息 - Chat: {message.chat_id}")
            return False

        # 检查是否只响应艾特
        if self.group_chat_config.get("only_reply_when_mentioned"):
            return await is_at_bot(message)

        # 默认处理所有群聊消息
        return True

    async def _handle_command(self, chat_id: str, command: str, user_id: str = None):
        """处理命令消息 - 使用策略模式"""
        try:
            # 解析命令和参数
            parts = command.strip().split(" ")
            command_name = parts[0].lower()
            args = parts[1:] if len(parts) > 1 else []

            # 创建命令上下文
            context = SystemCommandContext(
                chat_id=chat_id, user_id=user_id, command=command_name, args=args
            )

            # 获取命令策略并执行
            command_strategy = self.command_registry.get_command(command_name)
            result = await command_strategy.execute(context)

            if not result.success:
                logger.warning(f"命令执行失败: {command_name}, 错误: {result.error}")

        except Exception as e:
            logger.error(f"处理命令失败: {command}, 错误: {str(e)}", exc_info=True)
            send_text_message(chat_id, "❌ 处理命令时出现错误，请稍后重试")

    async def process_card_action(self, chat_id: str, action: CallBackAction):
        """处理卡片交互 - 策略模式实现"""
        try:
            action_data = action.value
            action_type = action_data.get("action")

            if not action_type:
                logger.error("卡片动作缺少action类型")
                send_text_message(chat_id, "❌ 无效的卡片动作")
                return

            # 获取动作策略
            strategy = self.card_action_registry.get_action(action_type)
            if not strategy:
                logger.warning(f"未找到动作策略: {action_type}")
                send_text_message(chat_id, f"❌ 未知的卡片动作: {action_type}")
                return

            # 创建执行上下文
            context = CardActionContext(
                chat_id=chat_id, action_data=action_data, action=action
            )

            # 提取 user_id（点击者）
            # 优先使用飞书回调对象中的 input_value/operator(open_id) 注入值（由 ws handler 传入）
            # 其次才使用 action.value 中携带的 user_id（容易被伪造/过期）
            if getattr(action, "operator", None) and getattr(action.operator, "open_id", None):
                context.user_id = action.operator.open_id
            elif "user_id" in action_data:
                context.user_id = action_data["user_id"]

            # 执行策略
            result = await strategy.execute(context)

            # 发送结果消息（如果需要）
            if result.need_send_message and result.message:
                send_text_message(chat_id, result.message)

        except Exception as e:
            logger.error(f"处理卡片交互失败: {e}", exc_info=True)
            send_text_message(chat_id, "❌ 处理卡片交互时出现错误")

    def _validate_path_access(self, chat_id: str, path: str, user_id: str) -> bool:
        """验证用户权限和路径合法性

        Args:
            chat_id: 聊天ID
            path: 要验证的路径
            user_id: 用户ID

        Returns:
            True if path is valid and user is authorized, False otherwise
        """
        # 验证用户权限
        if user_id not in settings.ALLOWED_USERS:
            send_text_message(chat_id, "❌ 您没有权限执行此操作")
            return False

        # 验证路径是否有效
        if not path or not os.path.exists(path) or not os.path.isdir(path):
            send_text_message(chat_id, f"❌ 无效目录: {path}")
            return False

        # 安全的路径边界检查
        path_real = os.path.realpath(path)
        allowed = False
        for base_dir in settings.AVAILABLE_DIRECTORIES:
            base_real = os.path.realpath(base_dir)
            if path_real.startswith(base_real + os.sep) or path_real == base_real:
                allowed = True
                break

        if not allowed:
            send_text_message(chat_id, "❌ 超出允许的目录范围")
            return False

        return True

    async def _handle_browse_directory(
        self, chat_id: str, target_path: str, user_id: str
    ):
        """处理浏览目录命令，显示带面包屑的目录卡片"""
        try:
            # 获取子目录
            from app.handler.command_handler import get_subdirectories

            base_path = _find_base_path(target_path, settings.AVAILABLE_DIRECTORIES)
            base_depth = _calculate_relative_depth(target_path, base_path)

            subdirs = get_subdirectories(
                target_path,
                max_count=settings.MAX_SUBDIRS_PER_PAGE,
                max_depth=settings.MAX_BROWSE_DEPTH,
                base_depth=base_depth,
            )

            # 构建面包屑
            breadcrumb = _build_breadcrumb(target_path, settings.AVAILABLE_DIRECTORIES)

            # 判断是否可以返回上级
            can_go_back = base_depth > 0

            # 创建卡片消息
            card_message = {
                "config": {"wide_screen_mode": True},
                "header": {
                    "title": {"tag": "plain_text", "content": "📂 选择工作目录"},
                    "template": "blue",
                },
                "elements": [],
            }

            # 添加面包屑导航
            card_message["elements"].append(
                {
                    "tag": "div",
                    "text": {"tag": "lark_md", "content": f"**{breadcrumb}**"},
                }
            )

            # 添加返回按钮（如果不在根目录）
            if can_go_back:
                card_message["elements"].append(
                    {
                        "tag": "action",
                        "actions": [
                            {
                                "tag": "button",
                                "text": {"tag": "plain_text", "content": "⬆️ 返回上级"},
                                "type": "default",
                                "value": {
                                    "action": "navigate_back",
                                    "current_path": target_path,
                                    "chat_id": chat_id,
                                    "user_id": user_id,
                                },
                            }
                        ],
                    }
                )

            card_message["elements"].append({"tag": "hr"})

            # 如果没有子目录，显示提示
            if not subdirs:
                card_message["elements"].append(
                    {
                        "tag": "div",
                        "text": {"tag": "lark_md", "content": "📭 此目录为空"},
                    }
                )
            else:
                # 添加目录列表
                card_message["elements"].append(
                    {
                        "tag": "div",
                        "text": {
                            "tag": "lark_md",
                            "content": f"**📁 子目录列表 (共 {len(subdirs)} 个):**",
                        },
                    }
                )

                card_message["elements"].append({"tag": "hr"})

                # 显示每个子目录
                for subdir in subdirs:
                    # 添加目录名称
                    card_message["elements"].append(
                        {
                            "tag": "div",
                            "text": {"tag": "lark_md", "content": f"📁 {subdir.name}"},
                        }
                    )

                    # 构建按钮列表
                    actions = []

                    # 如果可以继续浏览，添加"进入此目录"按钮
                    if subdir.can_browse:
                        actions.append(
                            {
                                "tag": "button",
                                "text": {
                                    "tag": "plain_text",
                                    "content": "👣 进入此目录",
                                },
                                "type": "default",
                                "value": {
                                    "action": "browse_directory",
                                    "path": subdir.path,
                                    "chat_id": chat_id,
                                    "user_id": user_id,
                                },
                            }
                        )

                    # 添加"选择"按钮
                    actions.append(
                        {
                            "tag": "button",
                            "text": {"tag": "plain_text", "content": "✅ 选择"},
                            "type": "primary",
                            "value": {
                                "action": "select_and_set_cwd",
                                "path": subdir.path,
                                "chat_id": chat_id,
                                "user_id": user_id,
                            },
                        }
                    )

                    # 添加"创建群聊"按钮
                    actions.append(
                        {
                            "tag": "button",
                            "text": {"tag": "plain_text", "content": "创建群聊"},
                            "type": "default",
                            "value": {
                                "action": "create_group_chat",
                                "path": subdir.path,
                                "dir_name": subdir.name,
                                "chat_id": chat_id,
                                "user_id": user_id,
                            },
                        }
                    )

                    # 如果启用了 add_dirs，添加"添加到工作空间"按钮
                    if settings.ADD_DIRS_ENABLED:
                        actions.append(
                            {
                                "tag": "button",
                                "text": {
                                    "tag": "plain_text",
                                    "content": "➕ 添加到工作空间",
                                },
                                "type": "default",
                                "value": {
                                    "action": "add_to_workspace",
                                    "path": subdir.path,
                                    "chat_id": chat_id,
                                    "user_id": user_id,
                                },
                            }
                        )

                    card_message["elements"].append(
                        {"tag": "action", "actions": actions}
                    )

            # 添加底部深度信息
            if base_depth < settings.MAX_BROWSE_DEPTH:
                depth_info = f"📍 当前深度: {base_depth}/{settings.MAX_BROWSE_DEPTH}"
            else:
                depth_info = f"📍 当前深度: {base_depth}/{settings.MAX_BROWSE_DEPTH} (已达最大深度)"

            card_message["elements"].append({"tag": "hr"})
            card_message["elements"].append(
                {"tag": "div", "text": {"tag": "lark_md", "content": depth_info}}
            )

            send_interactive_card(chat_id, card_message)

        except Exception as e:
            logger.error(f"浏览目录失败: {e}", exc_info=True)
            send_text_message(chat_id, f"❌ 浏览目录失败: {str(e)}")


# 全局服务实例，将在初始化时设置 message_sender
message_service = MessageService()
