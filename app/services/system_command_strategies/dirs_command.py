"""Dirs command strategy."""

from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
    CommandResult,
    SystemCommandContext,
)


class DirsCommandStrategy(BaseSystemCommandStrategy):
    """Strategy for handling /dirs command."""

    @property
    def command_name(self) -> str:
        return "/dirs"

    @property
    def description(self) -> str:
        return "查看当前工作空间中的附加目录"

    async def execute(self, context: SystemCommandContext) -> CommandResult:
        """Execute the dirs command."""
        # Lazy import to avoid circular imports
        from app.handler.command_handler import _handle_dirs_command

        await _handle_dirs_command(context.chat_id, context.user_id)
        return CommandResult(success=True, message="Dirs command executed")
