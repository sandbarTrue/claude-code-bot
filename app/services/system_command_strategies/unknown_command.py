"""Unknown command strategy - forwards to Claude."""

from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
    CommandResult,
    SystemCommandContext,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


class UnknownCommandStrategy(BaseSystemCommandStrategy):
    """Strategy for handling unknown commands by forwarding to Claude."""

    @property
    def command_name(self) -> str:
        return "unknown"

    @property
    def description(self) -> str:
        return "将未识别的命令传递给Claude处理"

    async def execute(self, context: SystemCommandContext) -> CommandResult:
        """Execute the unknown command by forwarding to Claude."""
        # Lazy import to avoid circular imports
        from app.services.message_service import _forward_to_agent

        logger.info(f"将未识别的命令传递给 Claude: {context.command}")
        await _forward_to_agent(context.chat_id, context.user_id, context.command)
        return CommandResult(
            success=True,
            message=f"Forwarded unknown command to Claude: {context.command}",
        )

    def can_handle(self, command: str) -> bool:
        """This strategy handles any command."""
        return True
