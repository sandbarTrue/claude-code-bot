"""Model selection command strategy."""

from app.client.lark_http_api import send_interactive_card, send_text_message
from app.config import settings
from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
    CommandResult,
    SystemCommandContext,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ModelSelectionCommandStrategy(BaseSystemCommandStrategy):
    """Strategy for handling /model command."""

    @property
    def command_name(self) -> str:
        return "/model"

    @property
    def description(self) -> str:
        return "选择 AI 模型"

    async def execute(self, context: SystemCommandContext) -> CommandResult:
        """执行模型选择命令"""
        try:
            chat_id = context.chat_id

            # 获取当前设置的模型
            current_model = settings.CLAUDE_AGENT_MODEL or "default"

            # 模型配置
            models = [
                {
                    "key": "opus",
                    "name": "Claude Opus",
                    "emoji": "🚀",
                    "description": "最强大，适合复杂任务",
                    "cost": "💰💰💰 成本最高",
                    "color": "red",
                },
                {
                    "key": "sonnet",
                    "name": "Claude Sonnet",
                    "emoji": "⚡",
                    "description": "平衡性能，推荐日常使用",
                    "cost": "💰💰 成本适中",
                    "color": "blue",
                },
                {
                    "key": "haiku",
                    "name": "Claude Haiku",
                    "emoji": "🔥",
                    "description": "最快速，适合简单任务",
                    "cost": "💰 成本最低",
                    "color": "green",
                },
                {
                    "key": "default",
                    "name": "默认模型",
                    "emoji": "🤖",
                    "description": "使用 SDK 默认配置",
                    "cost": "💡 通常是 Sonnet",
                    "color": "grey",
                },
            ]

            # 构建卡片内容
            card_content = {
                "config": {"wide_screen_mode": True},
                "header": {
                    "title": {"tag": "plain_text", "content": "🤖 AI 模型选择"},
                    "template": "blue",
                },
                "elements": [],
            }

            # 添加当前模型信息
            current_model_display = current_model.upper() if current_model != "default" else "默认"
            card_content["elements"].append(
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": f"**当前全局模型**: {current_model_display}",
                    },
                }
            )

            card_content["elements"].append({"tag": "hr"})

            # 添加说明
            card_content["elements"].append(
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": "**选择全局默认模型**（影响所有后续对话）:",
                    },
                }
            )

            # 为每个模型添加卡片元素
            for model in models:
                is_current = (model["key"] == current_model) or (
                    current_model == "default" and model["key"] == "default"
                )
                current_marker = " ✅ " if is_current else ""

                # 模型信息
                model_info = (
                    f"{model['emoji']} **{model['name']}**{current_marker}\n"
                    f"- {model['description']}\n"
                    f"- {model['cost']}"
                )

                card_content["elements"].append(
                    {"tag": "div", "text": {"tag": "lark_md", "content": model_info}}
                )

                # 选择按钮
                button_text = "当前使用" if is_current else "选择此模型"
                button_type = "primary" if not is_current else "default"

                card_content["elements"].append(
                    {
                        "tag": "action",
                        "actions": [
                            {
                                "tag": "button",
                                "text": {"tag": "plain_text", "content": button_text},
                                "type": button_type,
                                "disabled": is_current,
                                "value": {
                                    "action": "select_global_model",
                                    "model": model["key"],
                                    "chat_id": chat_id,
                                    "user_id": context.user_id,
                                },
                            }
                        ],
                    }
                )

                card_content["elements"].append({"tag": "hr"})

            # 添加提示信息
            card_content["elements"].append(
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": (
                            "**💡 临时使用其他模型**\n"
                            "发送消息时使用前缀：\n"
                            "- `@model:opus` 你的问题\n"
                            "- `@model:sonnet` 你的问题\n"
                            "- `@model:haiku` 你的问题"
                        ),
                    },
                }
            )

            # 发送交互式卡片
            send_interactive_card(chat_id, card_content)

            return CommandResult(success=True, message="已发送模型选择卡片")

        except Exception as e:
            logger.error(f"执行模型选择命令失败: {e}", exc_info=True)
            send_text_message(context.chat_id, f"❌ 发送模型选择卡片失败: {str(e)}")
            return CommandResult(
                success=False, error=str(e), message="Failed to send model selection card"
            )
