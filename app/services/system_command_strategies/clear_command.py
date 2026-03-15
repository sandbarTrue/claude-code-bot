"""Clear command strategy."""

from app.client.lark_http_api import send_text_message
from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
    CommandResult,
    SystemCommandContext,
)


class ClearCommandStrategy(BaseSystemCommandStrategy):
    """Strategy for handling /clear command."""

    @property
    def command_name(self) -> str:
        return "/clear"

    @property
    def description(self) -> str:
        return "清除会话历史"

    async def execute(self, context: SystemCommandContext) -> CommandResult:
        """Execute the clear command."""
        # Lazy import to avoid circular imports
        from app.client.agent_client_facade import agent_client

        if context.chat_id:
            # 重置会话（清除对话上下文）
            reset_success = await agent_client.reset_chat(context.chat_id)
            if reset_success:
                send_text_message(context.chat_id, "✅ 已清除会话历史并开启新的对话")
                return CommandResult(
                    success=True, message="Session cleared successfully"
                )
            else:
                send_text_message(context.chat_id, "❌ 清除会话历史失败，请稍后重试")
                return CommandResult(success=False, error="Failed to clear session")
        else:
            send_text_message(context.chat_id, "❌ 没有找到活跃会话")
            return CommandResult(success=False, error="No active session found")
