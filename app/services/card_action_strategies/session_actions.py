"""会话相关的卡片动作策略"""

from pathlib import Path

from app.client.agent_client_facade import agent_client
from app.client.lark_http_api import create_group_chat, send_text_message
from app.config import settings
from app.services.card_action_strategies.base_action import (
    BaseCardActionStrategy,
    CardActionContext,
    CardActionResult,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ShowSessionDetailAction(BaseCardActionStrategy):
    """显示会话详情动作策略"""

    @property
    def action_type(self) -> str:
        return "show_session_detail"

    @property
    def description(self) -> str:
        return "显示会话详细信息"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行显示会话详情动作"""
        try:
            # 验证必需参数
            validation_result = self.validate_required_params(
                context, ["session_id", "file_path"]
            )
            if validation_result:
                return validation_result

            session_id = context.action_data.get("session_id")
            file_path = context.action_data.get("file_path")

            if not session_id or not file_path:
                send_text_message(context.chat_id, "❌ 缺少必要的参数")
                return CardActionResult(
                    success=False, need_send_message=False, error="缺少必要的参数"
                )

            from app.services.sessions_service import sessions_service

            detail = await sessions_service.get_session_detail(session_id, file_path)
            if detail:
                await sessions_service.send_session_detail_card(context.chat_id, detail)
                return CardActionResult(
                    success=True, need_send_message=False, message="会话详情显示成功"
                )
            else:
                send_text_message(context.chat_id, "❌ 获取会话详情失败")
                return CardActionResult(
                    success=False, need_send_message=False, error="获取会话详情失败"
                )

        except Exception as e:
            logger.error(f"显示会话详情失败: {e}", exc_info=True)
            return CardActionResult(
                success=False, error=str(e), message=f"❌ 显示会话详情失败: {str(e)}"
            )


class ResumeInCurrentChatAction(BaseCardActionStrategy):
    """在当前聊天恢复会话动作策略"""

    @property
    def action_type(self) -> str:
        return "resume_in_current_chat"

    @property
    def description(self) -> str:
        return "在当前聊天恢复会话"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行在当前聊天恢复会话动作"""
        try:
            # 验证必需参数
            validation_result = self.validate_required_params(context, ["session_id"])
            if validation_result:
                return validation_result

            session_id = context.action_data.get("session_id")
            if not session_id:
                send_text_message(context.chat_id, "❌ 缺少会话 ID")
                return CardActionResult(
                    success=False, need_send_message=False, error="缺少会话 ID"
                )

            # 权限验证（如果有 user_id）
            if context.user_id and context.user_id not in settings.ALLOWED_USERS:
                send_text_message(context.chat_id, "❌ 您没有权限执行此操作")
                return CardActionResult(
                    success=False, need_send_message=False, error="权限不足"
                )

            from app.client.agent_client.models import SessionCreateMode, SessionCreateSpec

            await agent_client.ensure_chat_session(
                context.chat_id,
                desired=SessionCreateSpec(
                    mode=SessionCreateMode.resume,
                    resume_session_id=session_id,
                    fork_session=False,
                ),
            )
            success = True

            if success:
                from app.services.sessions_service import sessions_service

                # 获取会话文件路径
                sessions = await sessions_service.get_sessions_list(context.chat_id)
                session_info = next(
                    (s for s in sessions if s.session_id == session_id), None
                )

                message_parts = [
                    f"✅ 已恢复会话 `{session_id[:12]}...`\n\n",
                    f"工作目录已自动恢复到原会话的目录。\n\n",
                ]

                # 如果找到会话信息，获取并展示历史消息
                if session_info:
                    recent_messages = sessions_service.get_recent_messages(
                        session_id, session_info.file_path, limit=20
                    )

                    if recent_messages:
                        message_parts.append("**📝 最近消息**\n\n")
                        message_parts.append(
                            sessions_service.format_messages_table(recent_messages)
                        )
                        message_parts.append("\n\n---\n\n")

                message_parts.append("您可以继续对话了。")

                send_text_message(
                    context.chat_id, "".join(message_parts), markdown=True
                )
                return CardActionResult(
                    success=True, need_send_message=False, message="会话恢复成功"
                )
            else:
                send_text_message(context.chat_id, "❌ 恢复会话失败，请稍后重试")
                return CardActionResult(
                    success=False, need_send_message=False, error="恢复会话失败"
                )

        except Exception as e:
            logger.error(f"恢复会话失败: {e}", exc_info=True)
            send_text_message(context.chat_id, "❌ 恢复会话失败，请稍后重试")
            return CardActionResult(
                success=False, need_send_message=False, error=str(e)
            )


class ResumeInNewGroupAction(BaseCardActionStrategy):
    """在新群聊恢复会话动作策略"""

    @property
    def action_type(self) -> str:
        return "resume_in_new_group"

    @property
    def description(self) -> str:
        return "在新群聊恢复会话"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行在新群聊恢复会话动作"""
        try:
            # 验证必需参数
            validation_result = self.validate_required_params(
                context, ["session_id", "dir_name"]
            )
            if validation_result:
                return validation_result

            session_id = context.action_data.get("session_id")
            dir_name = context.action_data.get("dir_name")

            if not session_id or not dir_name:
                send_text_message(context.chat_id, "❌ 缺少必要的参数")
                return CardActionResult(
                    success=False, need_send_message=False, error="缺少必要的参数"
                )

            # 权限验证（如果有 user_id）
            if context.user_id and context.user_id not in settings.ALLOWED_USERS:
                send_text_message(context.chat_id, "❌ 您没有权限执行此操作")
                return CardActionResult(
                    success=False, need_send_message=False, error="权限不足"
                )

            # 创建群聊（使用目录名称作为群聊名）
            group_name = f"One-{dir_name}"
            description = f"Lark Code BOT AI 工作群聊 - 会话: {session_id[:12]}..."

            # 调用飞书API创建群聊
            new_chat_id = await create_group_chat(
                name=group_name,
                user_ids=[context.user_id] if context.user_id else [],
                description=description,
            )

            if new_chat_id:
                # 在新群聊中恢复会话（使用 fork）
                from app.client.agent_client.models import SessionCreateMode, SessionCreateSpec

                await agent_client.ensure_chat_session(
                    new_chat_id,
                    desired=SessionCreateSpec(
                        mode=SessionCreateMode.resume,
                        resume_session_id=session_id,
                        fork_session=True,
                    ),
                )
                success = True

                if success:
                    from app.services.sessions_service import sessions_service

                    # 获取会话文件路径
                    sessions = await sessions_service.get_sessions_list(context.chat_id)
                    session_info = next(
                        (s for s in sessions if s.session_id == session_id), None
                    )

                    new_group_message_parts = [
                        f"✅ 群聊创建成功！\n\n",
                        f"🆔 会话 ID：`{session_id[:12]}...`\n",
                        f"🤖 已在新分支中恢复会话（工作目录已自动恢复）\n\n",
                    ]

                    # 如果找到会话信息，获取并展示历史消息
                    if session_info:
                        recent_messages = sessions_service.get_recent_messages(
                            session_id, session_info.file_path, limit=20
                        )

                        if recent_messages:
                            new_group_message_parts.append("**📝 最近消息**\n\n")
                            new_group_message_parts.append(
                                sessions_service.format_messages_table(recent_messages)
                            )
                            new_group_message_parts.append("\n\n---\n\n")

                    new_group_message_parts.append(
                        "您可以在不影响原会话的情况下继续对话。"
                    )

                    send_text_message(
                        new_chat_id, "".join(new_group_message_parts), markdown=True
                    )
                    send_text_message(
                        context.chat_id,
                        f"✅ 群聊创建成功！\n\n"
                        f"💬 群聊：{group_name}\n"
                        f"🔗 群聊 ID：`{new_chat_id}`\n\n"
                        f"请切换到新群聊开始对话。",
                    )
                    return CardActionResult(
                        success=True, need_send_message=False, message="群聊创建成功"
                    )
                else:
                    send_text_message(context.chat_id, "❌ 初始化 Claude 会话失败")
                    return CardActionResult(
                        success=False,
                        need_send_message=False,
                        error="初始化 Claude 会话失败",
                    )
            else:
                send_text_message(context.chat_id, "❌ 群聊创建失败")
                return CardActionResult(
                    success=False, need_send_message=False, error="群聊创建失败"
                )

        except Exception as e:
            logger.error(f"创建群聊失败: {e}", exc_info=True)
            send_text_message(context.chat_id, "❌ 创建群聊失败")
            return CardActionResult(
                success=False, need_send_message=False, error=str(e)
            )


class RefreshSessionsListAction(BaseCardActionStrategy):
    """刷新会话列表动作策略"""

    @property
    def action_type(self) -> str:
        return "refresh_sessions_list"

    @property
    def description(self) -> str:
        return "刷新会话列表"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行刷新会话列表动作"""
        try:
            from app.config import settings
            from app.services.sessions_service import sessions_service

            # 清除缓存（重新扫描会话）
            sessions_service._cache = None

            sessions = await sessions_service.get_sessions_list(context.chat_id)
            await sessions_service.send_sessions_list_card(
                context.chat_id,
                sessions,
                page=1,  # 刷新后回到第一页
                page_size=settings.SESSIONS_PAGE_SIZE,
            )

            return CardActionResult(
                success=True, need_send_message=False, message="会话列表刷新成功"
            )

        except Exception as e:
            logger.error(f"刷新会话列表失败: {e}", exc_info=True)
            return CardActionResult(
                success=False, error=str(e), message=f"❌ 刷新会话列表失败: {str(e)}"
            )
