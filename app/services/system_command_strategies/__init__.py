"""System command strategies for handling bot commands."""

"""System command strategies for handling bot commands."""

from .base_command import BaseSystemCommandStrategy, CommandResult, SystemCommandContext
from .clear_command import ClearCommandStrategy
from .dirs_command import DirsCommandStrategy
from .gitdiff_command import GitdiffCommandStrategy
from .help_command import HelpCommandStrategy
from .list_command import ListCommandStrategy
from .mcp_command import McpCommandStrategy
from .restart_command import RestartCommandStrategy
from .rewind_command import RewindCommandStrategy
from .status_command import StatusCommandStrategy
from .system_command_registry import SystemCommandRegistry
from .unknown_command import UnknownCommandStrategy

__all__ = [
    "BaseSystemCommandStrategy",
    "SystemCommandContext",
    "CommandResult",
    "SystemCommandRegistry",
    "HelpCommandStrategy",
    "StatusCommandStrategy",
    "ClearCommandStrategy",
    "RestartCommandStrategy",
    "ListCommandStrategy",
    "DirsCommandStrategy",
    "GitdiffCommandStrategy",
    "UnknownCommandStrategy",
    "RewindCommandStrategy",
    "McpCommandStrategy",
]
