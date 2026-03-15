from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.services.context_exporter import ExportContext, ExportOptions


class BaseExportFormatter(ABC):
    """Base export formatter."""

    @abstractmethod
    async def format(self, context: "ExportContext", options: "ExportOptions") -> str:
        """Format export content as a string."""

    @abstractmethod
    def file_extension(self) -> str:
        """Return the file extension."""
