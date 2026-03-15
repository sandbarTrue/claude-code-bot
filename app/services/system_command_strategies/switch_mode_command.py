"""Switch mode command strategy."""

from app.client.lark_http_api import send_text_message
from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
    CommandResult,
    SystemCommandContext,
)


class SwitchModeCommandStrategy(BaseSystemCommandStrategy):
    """Strategy for handling /mode command."""

    @property
    def command_name(self) -> str:
        return "/mode"

    @property
    def description(self) -> str:
        return "切换模式"

    async def execute(self, context: SystemCommandContext) -> CommandResult:
        """执行模式切换命令"""
        try:
            # 延迟导入避免循环依赖
            from app.client.lark_http_api import send_interactive_card

            chat_id = context.chat_id

            # 获取当前模式（从配置中获取默认模式）
            from app.config import settings

            # 模式配置
            modes = [
                {
                    "key": "default",
                    "name": "默认模式",
                    "description": "标准权限控制",
                    "color": "primary",
                },
                {
                    "key": "acceptEdits",
                    "name": "接受编辑模式",
                    "description": "自动接受编辑操作",
                    "color": "success",
                },
                {
                    "key": "plan",
                    "name": "计划模式",
                    "description": "需要确认工具执行",
                    "color": "warning",
                },
                {
                    "key": "bypassPermissions",
                    "name": "绕过权限模式",
                    "description": "跳过所有权限检查",
                    "color": "danger",
                },
            ]

            # 构建卡片内容
            card_content = {
                "header": {
                    "title": {"tag": "plain_text", "content": "🔄 模式切换"},
                    "template": "blue",
                },
                "elements": [{"tag": "markdown", "content": "请选择要切换的模式:"}],
            }

            # 添加模式按钮
            actions = []
            for mode in modes:
                actions.append(
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": f"{mode['name']}"},
                        "type": mode["color"],
                        "value": {
                            "action": "switch_mode",
                            "mode": mode["key"],
                            "chat_id": chat_id,
                        },
                    }
                )

            # 添加操作按钮组
            card_content["elements"].append({"tag": "action", "actions": actions})

            # 发送交互式卡片
            send_interactive_card(chat_id, card_content)

            return CommandResult(success=True, message="已发送模式切换卡片")

        except Exception as e:
            from app.utils.logger import get_logger

            logger = get_logger(__name__)
            logger.error(f"执行模式切换命令失败: {e}", exc_info=True)

            from app.client.lark_http_api import send_text_message

            send_text_message(context.chat_id, f"❌ 发送模式切换卡片失败: {str(e)}")

            return CommandResult(
                success=False, error=str(e), message="Failed to send mode switch card"
            )
