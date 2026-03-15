"""Status command strategy."""

from app.client.lark_http_api import send_text_message
from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
    CommandResult,
    SystemCommandContext,
)


class StatusCommandStrategy(BaseSystemCommandStrategy):
    """Strategy for handling /status command."""

    @property
    def command_name(self) -> str:
        return "/status"

    @property
    def description(self) -> str:
        return "查看当前会话状态"

    async def execute(self, context: SystemCommandContext) -> CommandResult:
        """Execute the status command."""
        if context.chat_id:
            status_text = f"""
📊 **会话状态**
• 聊天ID: {context.chat_id}
• 状态: 已连接
            """
            send_text_message(context.chat_id, status_text.strip())
            return CommandResult(success=True, message="Status message sent")
        else:
            send_text_message(context.chat_id, "❌ 没有找到活跃的会话")
            return CommandResult(success=False, error="No active session found")
