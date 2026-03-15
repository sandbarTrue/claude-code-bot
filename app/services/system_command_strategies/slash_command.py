"""Slash command strategy for executing Claude SDK slash commands."""

from typing import List

from app.client.agent_client_facade import agent_client
from app.client.lark_http_api import send_interactive_card
from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
    CommandResult,
    SystemCommandContext,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


class SlashCommandStrategy(BaseSystemCommandStrategy):
    """Strategy for handling /slash command to execute Claude SDK slash commands."""

    @property
    def command_name(self) -> str:
        return "/slash"

    @property
    def description(self) -> str:
        return "执行特殊的Slash命令"

    async def execute(self, context: SystemCommandContext) -> CommandResult:
        """Execute the slash command to show interactive card with available commands."""
        try:
            session = await agent_client.ensure_chat_session(context.chat_id)
            commands = list(getattr(session, "discovered_slash_commands", []) or [])

            if not commands:
                return CommandResult(
                    success=False,
                    message="❌ 暂未发现可用的 slash 命令（请先与 Claude 产生一次会话 init 事件）",
                )

            card_message = self._build_slash_command_card(
                commands, context.chat_id, context.user_id
            )

            send_interactive_card(context.chat_id, card_message)
            return CommandResult(success=True, message="已发送 slash 命令选择卡片")

        except Exception as e:
            logger.error(f"执行 /slash 命令失败: {e}", exc_info=True)
            return CommandResult(
                success=False, message=f"❌ 执行 /slash 命令失败: {str(e)}"
            )

    def _build_slash_command_card(
        self, commands: List[str], chat_id: str, user_id: str
    ) -> dict:
        """Build interactive card with dropdown for command selection and input for arguments."""
        options = []
        for cmd in commands:
            options.append(
                {
                    "text": {
                        "tag": "plain_text",
                        "content": str(cmd)[:100],
                    },
                    "value": str(cmd),
                }
            )

        card_message = {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": "🚀 执行 Agent Slash 命令"},
                "template": "blue",
            },
            "elements": [
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": "**选择命令并输入参数（可选）：**",
                    },
                },
                {
                    "tag": "form",
                    "name": "slash_command_form",
                    "elements": [
                        {
                            "tag": "select_static",
                            "placeholder": {
                                "tag": "plain_text",
                                "content": "选择要执行的slash命令",
                            },
                            "name": "command",
                            "options": options,
                            "required": True,
                        },
                        {
                            "tag": "input",
                            "input_type": "multiline_text",
                            "placeholder": {
                                "tag": "plain_text",
                                "content": "输入命令参数（可选）",
                            },
                            "name": "arguments",
                            "value": {},
                        },
                        {
                            "tag": "button",
                            "action_type": "form_submit",
                            "name": "submit",
                            "text": {"content": "提交命令", "tag": "lark_md"},
                            "value": {
                                "action": "execute_slash_command",
                                "chat_id": chat_id,
                                "user_id": user_id,
                            },
                            "type": "primary",
                        },
                    ],
                },
            ],
        }

        return card_message
