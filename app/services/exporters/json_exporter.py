from __future__ import annotations

import json
from datetime import datetime
from typing import TYPE_CHECKING

from .base_exporter import BaseExportFormatter

if TYPE_CHECKING:
    from app.services.context_exporter import ExportContext, ExportOptions


class JSONExportFormatter(BaseExportFormatter):
    """JSON export formatter."""

    async def format(self, context: "ExportContext", options: "ExportOptions") -> str:
        """Generate JSON export content."""
        messages_data = [
            {
                "role": msg.role,
                "content": msg.content,
                "timestamp": msg.timestamp,
            }
            for msg in context.messages
        ]

        export_data = {
            "metadata": {
                "session_id": context.session_id,
                "cwd": context.cwd,
                "project_path": context.project_path,
                "exported_at": datetime.now().isoformat(),
            },
            "session": {
                "title": context.title,
                "started_at": context.started_at.isoformat()
                if context.started_at
                else None,
                "message_count": len(context.messages),
                "file_size": context.file_size,
            },
            "messages": messages_data,
        }

        return json.dumps(export_data, ensure_ascii=False, indent=2)

    def file_extension(self) -> str:
        return "json"
