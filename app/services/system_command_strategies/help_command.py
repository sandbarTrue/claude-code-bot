"""Help command strategy."""

from typing import Optional

from app.client.agent_client_facade import agent_client
from app.client.lark_http_api import send_text_message
from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
    CommandResult,
    SystemCommandContext,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


class HelpCommandStrategy(BaseSystemCommandStrategy):
    """Strategy for handling /help command."""

    @property
    def command_name(self) -> str:
        return "/help"

    @property
    def description(self) -> str:
        return "显示帮助信息"

    async def execute(self, context: SystemCommandContext) -> CommandResult:
        """Execute help command."""
        # 获取缓存的 Claude 命令
        session = await agent_client.ensure_chat_session(context.chat_id)
        cached = getattr(session, "discovered_slash_commands", None)

        # 如果缓存为空，只展示提示（slash 命令列表会在 session init 后出现）
        if not cached:
            logger.info(
                f"Claude 内置命令列表暂不可用 - chat_id: {context.chat_id}"
            )
        # 构建 help 文本
        help_text = "🤖 **Lark Code Bot Agent 助手**\n\n"

        # 系统命令部分
        help_text += "### 📋 系统命令\n"
        system_commands = [
            ("/help", "显示帮助信息"),
            ("/clear", "清除当前会话历史"),
            ("/restart", "重启服务进程（适用于LarkCodeBot本身的开发者）"),
            ("/list", "显示可配置的工作目录列表（可选择目录）"),
            ("/dirs", "查看当前工作空间中的附加目录"),
            ("/gitdiff", "查看当前分支的Git变更"),
            ("/mode", "修改权限模式"),
            ("/sessions", "查看历史会话列表"),
            ("/export", "导出当前会话上下文"),
            ("/slash", "执行特殊的Slash命令"),
            ("/mcp", "查看当前环境下的mcp"),
            ("/rewind", "硬撤回当前未提交的变更"),
        ]
        for cmd, desc in system_commands:  # type: str, str
            help_text += f"• `{cmd}` - {desc}\n"

        # Claude 内置命令部分
        if cached:
            help_text += "\n### 🧠 Agent 内置命令\n"
            for slash_cmd in cached:
                help_text += f"• `/{slash_cmd}`\n"
        else:
            help_text += "\n> 💡 提示：首次使用请稍等，正在获取 Agent 内置命令列表..."

        help_text += "\n直接发送消息即可开始编程对话！"

        send_text_message(context.chat_id, help_text.strip(), markdown=True)
        return CommandResult(success=True, message="Help message sent")
