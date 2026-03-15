"""List command strategy."""

from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
    CommandResult,
    SystemCommandContext,
)


class ListCommandStrategy(BaseSystemCommandStrategy):
    """Strategy for handling /list command."""

    @property
    def command_name(self) -> str:
        return "/list"

    @property
    def description(self) -> str:
        return "显示可配置的工作目录列表（可选择目录）"

    async def execute(self, context: SystemCommandContext) -> CommandResult:
        """Execute the list command."""
        # Lazy import to avoid circular imports
        from app.handler.command_handler import _handle_list_command

        await _handle_list_command(context.chat_id, context.user_id)
        return CommandResult(success=True, message="List command executed")
