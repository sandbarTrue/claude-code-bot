"""Base classes for system command strategies."""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from pydantic import BaseModel


class SystemCommandContext(BaseModel):
    """Context for executing system commands."""

    chat_id: str
    user_id: Optional[str] = None
    command: str
    args: list[str] = []


class CommandResult(BaseModel):
    """Result of command execution."""

    success: bool = True
    message: Optional[str] = None
    error: Optional[str] = None
    data: Optional[Dict[str, Any]] = None


class BaseSystemCommandStrategy(ABC):
    """Base class for all system command strategies."""

    def __init__(self):
        """Initialize the command strategy."""
        pass

    @property
    @abstractmethod
    def command_name(self) -> str:
        """Return the command name (e.g., '/help')."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Return the command description."""
        pass

    @abstractmethod
    async def execute(self, context: SystemCommandContext) -> CommandResult:
        """Execute the command with the given context."""
        pass

    def get_full_command(self) -> str:
        """Get the full command with description."""
        return f"{self.command_name} - {self.description}"

    def can_handle(self, command: str) -> bool:
        """Check if this strategy can handle the given command."""
        return command.lower() == self.command_name.lower()
