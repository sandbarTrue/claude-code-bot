from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional

from app.config import settings
from app.models.session_models import RecentMessage, ClaudeSessionInfo
from app.services.exporters.json_exporter import JSONExportFormatter
from app.services.exporters.markdown_exporter import MarkdownExportFormatter
from app.services.file_uploader import file_uploader
from app.services.sessions_service import sessions_service
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ExportFormat(Enum):
    MARKDOWN = "markdown"
    JSON = "json"


@dataclass
class ExportOptions:
    """Export options."""

    session_id: str
    format: ExportFormat = ExportFormat.MARKDOWN
    include_timestamps: bool = True
    include_tool_details: bool = True


@dataclass
class ExportContext:
    """Export context data."""

    session_id: str
    cwd: str
    started_at: Optional[datetime]
    title: str
    messages: list[RecentMessage]
    project_path: str
    file_size: int


class ContextExporter:
    """Context export service that reuses SessionsService parsing."""

    async def get_session_context(
        self, session_info: ClaudeSessionInfo
    ) -> Optional[ExportContext]:
        """Build session context for export."""
        detail = await sessions_service.get_session_detail(
            session_info.session_id, session_info.file_path
        )
        if not detail:
            return None

        messages = sessions_service.get_messages_for_export(
            session_info.session_id, session_info.file_path
        )

        title = session_info.title or detail.title or "Untitled session"
        cwd = session_info.cwd or session_info.project_path or detail.project_path
        project_path = session_info.project_path or detail.project_path

        return ExportContext(
            session_id=session_info.session_id,
            cwd=cwd,
            started_at=session_info.modified_at,
            title=title,
            messages=messages,
            project_path=project_path,
            file_size=detail.file_size,
        )

    async def export_and_send(self, chat_id: str, options: ExportOptions) -> bool:
        """Export a session and send it to the user."""
        try:
            sessions = await sessions_service.get_sessions_list(chat_id)
            session_info = next(
                (s for s in sessions if s.session_id == options.session_id), None
            )
            if not session_info:
                logger.warning(f"Session not found: {options.session_id}")
                return False

            context = await self.get_session_context(session_info)
            if not context:
                return False

            if options.format == ExportFormat.MARKDOWN:
                formatter = MarkdownExportFormatter()
            elif options.format == ExportFormat.JSON:
                formatter = JSONExportFormatter()
            else:
                logger.error(f"Unsupported export format: {options.format}")
                return False

            content = await formatter.format(context, options)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_ext = formatter.file_extension()
            filename = (
                f"claude_conversation_{options.session_id[:12]}_{timestamp}.{file_ext}"
            )

            temp_dir = Path(settings.EXPORT_TEMP_DIR)
            temp_dir.mkdir(parents=True, exist_ok=True)
            file_path = temp_dir / filename

            file_path.write_text(content, encoding="utf-8")
            logger.info(f"Export file saved: {file_path}")

            return await file_uploader.upload_and_send_file(
                chat_id, str(file_path), filename
            )

        except Exception as e:
            logger.error(f"Session export failed: {e}", exc_info=True)
            return False


context_exporter = ContextExporter()
