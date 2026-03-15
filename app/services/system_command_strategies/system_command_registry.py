"""System command registry for managing command strategies."""

from typing import Dict, List, Optional

from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
)
from app.services.system_command_strategies.clear_command import ClearCommandStrategy
from app.services.system_command_strategies.dirs_command import DirsCommandStrategy
from app.services.system_command_strategies.gitdiff_command import (
    GitdiffCommandStrategy,
)
from app.services.system_command_strategies.help_command import HelpCommandStrategy
from app.services.system_command_strategies.list_command import ListCommandStrategy
from app.services.system_command_strategies.mcp_command import McpCommandStrategy
from app.services.system_command_strategies.model_command import (
    ModelSelectionCommandStrategy,
)
from app.services.system_command_strategies.notes_command import (
    NotesCommandStrategy,
)
from app.services.system_command_strategies.restart_command import (
    RestartCommandStrategy,
)
from app.services.system_command_strategies.rewind_command import RewindCommandStrategy
from app.services.system_command_strategies.sessions_command import SessionsCommandStrategy
from app.services.system_command_strategies.slash_command import SlashCommandStrategy
from app.services.system_command_strategies.status_command import StatusCommandStrategy
from app.services.system_command_strategies.switch_mode_command import SwitchModeCommandStrategy
from app.services.system_command_strategies.unknown_command import UnknownCommandStrategy
from app.services.system_command_strategies.export_command import ExportCommandStrategy

from app.utils.logger import get_logger

logger = get_logger(__name__)


class SystemCommandRegistry:
    """Registry for managing system command strategies."""

    def __init__(self, content_parser=None):
        """Initialize the command registry."""
        self._commands: Dict[str, BaseSystemCommandStrategy] = {}
        self._unknown_command = UnknownCommandStrategy()
        self._content_parser = content_parser
        self._register_default_commands()

    def _register_default_commands(self):
        """Register all default system commands."""
        commands = [
            HelpCommandStrategy(),
            ClearCommandStrategy(),
            RestartCommandStrategy(),
            ListCommandStrategy(),
            DirsCommandStrategy(),
            GitdiffCommandStrategy(),
            SwitchModeCommandStrategy(),
            ModelSelectionCommandStrategy(),
            SessionsCommandStrategy(),
            NotesCommandStrategy(),
            SlashCommandStrategy(),
            RewindCommandStrategy(),
            McpCommandStrategy(),
            ExportCommandStrategy(),
        ]

        for command in commands:
            self.register_command(command)

    def register_command(self, command: BaseSystemCommandStrategy):
        """Register a command strategy."""
        self._commands[command.command_name.lower()] = command
        logger.info(f"Registered system command: {command.command_name}")

    def get_command(self, command_name: str) -> BaseSystemCommandStrategy:
        """Get a command strategy by name."""
        command = self._commands.get(command_name.lower())
        if command:
            return command
        return self._unknown_command

    def get_all_commands(self) -> List[BaseSystemCommandStrategy]:
        """Get all registered commands."""
        return list(self._commands.values())

    def is_valid_command(self, command_name: str) -> bool:
        """Check if a command is valid."""
        return command_name.lower() in self._commands
