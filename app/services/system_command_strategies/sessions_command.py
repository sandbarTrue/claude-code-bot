"""Sessions command strategy."""

from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
    CommandResult,
    SystemCommandContext,
)


class SessionsCommandStrategy(BaseSystemCommandStrategy):
    """Strategy for handling /sessions command."""

    @property
    def command_name(self) -> str:
        return "/sessions"

    @property
    def description(self) -> str:
        return "查看历史会话列表"

    async def execute(self, context: SystemCommandContext) -> CommandResult:
        """Execute the sessions command."""
        from app.config import settings
        from app.services.sessions_service import sessions_service

        try:
            # 获取会话列表
            sessions = await sessions_service.get_sessions_list(context.chat_id)

            # 发送会话列表卡片（第一页）
            await sessions_service.send_sessions_list_card(
                context.chat_id, sessions, page=1, page_size=settings.SESSIONS_PAGE_SIZE
            )

            return CommandResult(success=True, message="Sessions command executed")
        except Exception as e:
            from app.client.lark_http_api import send_text_message
            from app.utils.logger import get_logger

            logger = get_logger(__name__)
            logger.error(f"处理 /sessions 命令失败: {e}", exc_info=True)
            send_text_message(context.chat_id, "❌ 获取会话列表失败，请稍后重试")
            return CommandResult(success=False, error=str(e))
