"""Create group chat action strategy."""

import os

from app.client.lark_http_api import create_group_chat
from app.config import settings
from app.services.card_action_strategies.base_action import (
    BaseCardActionStrategy,
    CardActionContext,
    CardActionResult,
)
from app.services.card_action_strategies.validators import CardActionValidator
from app.utils.logger import get_logger

logger = get_logger(__name__)


class CreateGroupChatAction(BaseCardActionStrategy):
    """创建群聊动作策略"""

    @property
    def action_type(self) -> str:
        return "create_group_chat"

    @property
    def description(self) -> str:
        return "创建群聊"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行创建群聊动作"""
        try:
            # 验证必需参数
            validation_result = self.validate_required_params(
                context, ["path", "user_id", "dir_name"]
            )
            if validation_result:
                return validation_result

            selected_path = context.action_data["path"]
            user_id = context.action_data["user_id"]
            dir_name = context.action_data["dir_name"]

            # 验证用户权限
            permission_result = CardActionValidator.validate_user_permission(
                user_id, context.chat_id
            )
            if permission_result:
                return permission_result

            # 验证路径存在
            path_result = CardActionValidator.validate_path_exists(
                selected_path, context.chat_id
            )
            if path_result:
                return path_result

            # 发送处理中提示
            from app.services.message_service import send_text_message

            send_text_message(context.chat_id, f"⏳ 正在创建群聊，目录：{dir_name}...")

            # 创建群聊
            group_name = f"One-{dir_name}"
            description = f"Lark Code Bot AI工作群聊 - 工作目录: {selected_path}"

            # 调用飞书API创建群聊
            new_chat_id = await create_group_chat(
                name=group_name,
                user_ids=[user_id],  # 只包含当前用户
                description=description,
            )

            if new_chat_id:
                # 创建成功，初始化新的会话工作目录
                from app.client.agent_client_facade import agent_client

                await agent_client.ensure_chat_session(new_chat_id)
                result = await agent_client.update_workspace(new_chat_id, cwd=selected_path)
                success = bool(result and result.recreated)

                if success:
                    # 发送成功消息到新群聊
                    welcome_msg = f"""✅ 群聊创建成功！

📂 工作目录：{selected_path}
🤖 我是One Code AI助手，已准备好为您服务

您可以直接在这里与我对话，我将在指定目录下执行操作。"""

                    send_text_message(new_chat_id, welcome_msg)

                    # 在原聊天中发送确认信息
                    return CardActionResult(
                        success=True,
                        message=f"✅ 群聊创建成功！\n\n📂 目录：{selected_path}\n💬 群聊：{group_name}\n🔗 群聊ID：{new_chat_id}\n\n请切换到新群聊开始对话。",
                        need_send_message=True,
                    )
                else:
                    return CardActionResult(
                        success=False,
                        message="❌ 初始化 Agent 会话失败",
                        need_send_message=True,
                    )
            else:
                return CardActionResult(
                    success=False, message="❌ 群聊创建失败", need_send_message=True
                )

        except Exception as e:
            logger.error(f"创建群聊失败: {e}", exc_info=True)
            return CardActionResult(
                success=False, error=str(e), message=f"❌ 创建群聊时发生错误: {str(e)}"
            )
