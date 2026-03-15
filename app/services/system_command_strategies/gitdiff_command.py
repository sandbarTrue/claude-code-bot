"""Git diff command strategy."""

from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
    CommandResult,
    SystemCommandContext,
)


class GitdiffCommandStrategy(BaseSystemCommandStrategy):
    """Strategy for handling /gitdiff command."""

    @property
    def command_name(self) -> str:
        return "/gitdiff"

    @property
    def description(self) -> str:
        return "查看当前分支的Git变更"

    async def execute(self, context: SystemCommandContext) -> CommandResult:
        """Execute the gitdiff command."""
        # Lazy import to avoid circular imports
        from app.handler.command_handler import _handle_gitdiff_command

        await _handle_gitdiff_command(context.chat_id)
        return CommandResult(success=True, message="Gitdiff command executed")
