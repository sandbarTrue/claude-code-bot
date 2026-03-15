from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from app.services.sessions_service import sessions_service
from .base_exporter import BaseExportFormatter

if TYPE_CHECKING:
    from app.services.context_exporter import ExportContext, ExportOptions


class MarkdownExportFormatter(BaseExportFormatter):
    """Markdown export formatter."""

    async def format(self, context: "ExportContext", options: "ExportOptions") -> str:
        """Generate Markdown export content."""
        lines: list[str] = []

        lines.append("# Claude Code Conversation Export")
        lines.append("")
        lines.append(f"**Session ID**: `{context.session_id}`")
        lines.append(f"**Working Directory**: `{context.cwd}`")
        lines.append(f"**Project Path**: `{context.project_path}`")

        if options.include_timestamps:
            lines.append(
                f"**Exported At**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )

        lines.append("")
        lines.append("---")
        lines.append("")

        lines.append("## Summary")
        lines.append(f"- Session Title: {context.title}")
        lines.append(f"- Message Count: {len(context.messages)}")
        lines.append(f"- File Size: {context.file_size / 1024:.2f} KB")
        lines.append("")
        lines.append("---")
        lines.append("")

        lines.append("## Conversation")
        if context.messages:
            lines.append(sessions_service.format_messages_table(context.messages))
        else:
            lines.append("No messages available.")

        return "\n".join(lines)

    def file_extension(self) -> str:
        return "md"
