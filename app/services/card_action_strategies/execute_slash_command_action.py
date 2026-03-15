"""Execute slash command action strategy."""

from app.client.lark_http_api import send_text_message
from app.services.card_action_strategies.base_action import (
    BaseCardActionStrategy,
    CardActionContext,
    CardActionResult,
)
from app.services.message_service import _forward_to_agent
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ExecuteSlashCommandAction(BaseCardActionStrategy):
    """Execute slash command action strategy."""

    @property
    def action_type(self) -> str:
        return "execute_slash_command"

    @property
    def description(self) -> str:
        return "执行 Agent slash 命令"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """Execute the slash command with arguments."""
        try:
            # Validate required parameters
            validation_result = self.validate_required_params(context, ["chat_id"])
            if validation_result:
                return validation_result

            # Get form data from action
            form_data = context.action.form_value
            command = form_data.get("command", "").strip()
            arguments = form_data.get("arguments", "").strip()

            if not command:
                return CardActionResult(
                    success=False, error="未选择命令", message="❌ 请先选择一个命令"
                )

            # Build full command
            full_command = f"/{command} {arguments}".strip()

            logger.info(
                f"执行 Agent slash 命令 - chat_id: {context.chat_id}, command: {full_command}"
            )

            send_text_message(
                chat_id=context.chat_id,
                text="✅ 提交命令 " + full_command,
            )
            # Send command to Claude
            await _forward_to_agent(
                chat_id=context.chat_id,
                user_id=context.user_id,
                content=full_command,
                is_group_chat=False,
            )

            return CardActionResult(
                success=True,
                message=f"✅ 已执行命令: `{full_command}`",
                need_send_message=True,
            )

        except Exception as e:
            logger.error(f"执行 slash 命令失败: {e}", exc_info=True)
            return CardActionResult(
                success=False, error=str(e), message=f"❌ 执行命令失败: {str(e)}"
            )
