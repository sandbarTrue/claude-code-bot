"""Export command strategy."""

from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
    SystemCommandContext,
    CommandResult,
)


class ExportCommandStrategy(BaseSystemCommandStrategy):
    """Export command handler."""

    @property
    def command_name(self) -> str:
        return "/export"

    @property
    def description(self) -> str:
        return "Export the current session (save as Markdown and send)"

    async def execute(self, context: SystemCommandContext) -> CommandResult:
        from app.client.claude_client import claude_client
        from app.client.lark_http_api import send_text_message
        from app.config import settings
        from app.services.context_exporter import (
            context_exporter,
            ExportFormat,
            ExportOptions,
        )
        from app.services.sessions_service import sessions_service
        from app.utils.logger import get_logger

        logger = get_logger(__name__)

        try:
            if not settings.EXPORT_ENABLED:
                send_text_message(context.chat_id, "Export feature is disabled.")
                return CommandResult(success=False, error="Export feature is disabled")

            args = context.args
            export_format = ExportFormat.MARKDOWN
            session_id = None

            for arg in args:
                arg_lower = arg.lower()
                if arg_lower in {"json"}:
                    export_format = ExportFormat.JSON
                    continue
                if arg_lower in {"markdown", "md"}:
                    export_format = ExportFormat.MARKDOWN
                    continue
                if session_id is None:
                    if arg_lower.startswith("session-"):
                        session_id = arg[len("session-") :]
                    else:
                        session_id = arg

            if not session_id:
                current_client = claude_client._clients.get(context.chat_id)
                resume_id = None
                if current_client:
                    resume_id = getattr(current_client.options, "resume", None)

                if resume_id:
                    session_id = resume_id
                else:
                    session_mapping = [
                        (sid, info)
                        for sid, info in claude_client._session_to_user.items()
                        if info.get("chat_id") == context.chat_id
                    ]
                    if session_mapping:
                        session_id = session_mapping[-1][0]

            if not session_id:
                sessions_list = await sessions_service.get_sessions_list(context.chat_id)
                if sessions_list:
                    session_id = sessions_list[0].session_id

            if not session_id:
                send_text_message(context.chat_id, "No session found to export.")
                return CommandResult(success=False, error="No session found to export")

            sessions = await sessions_service.get_sessions_list(context.chat_id)
            session_info = next(
                (s for s in sessions if s.session_id == session_id), None
            )
            if not session_info:
                send_text_message(context.chat_id, "Session not found.")
                return CommandResult(success=False, error="Session not found")

            options = ExportOptions(
                session_id=session_id,
                format=export_format,
                include_timestamps=True,
                include_tool_details=True,
            )

            success = await context_exporter.export_and_send(context.chat_id, options)

            if success:
                send_text_message(context.chat_id, "Export completed. File sent.")
                return CommandResult(success=True, message="Export completed")

            send_text_message(context.chat_id, "Export failed.")
            return CommandResult(success=False, error="Export failed")

        except Exception as e:
            logger.error(f"Export command failed: {e}", exc_info=True)
            send_text_message(context.chat_id, "Export error.")
            return CommandResult(success=False, error=str(e))
