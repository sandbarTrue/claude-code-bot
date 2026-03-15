"""Select global model action strategy."""

import os

from app.client.lark_http_api import send_text_message
from app.config import settings
from app.services.card_action_strategies.base_action import (
    BaseCardActionStrategy,
    CardActionContext,
    CardActionResult,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


class SelectGlobalModelAction(BaseCardActionStrategy):
    """选择全局模型动作策略"""

    @property
    def action_type(self) -> str:
        return "select_global_model"

    @property
    def description(self) -> str:
        return "选择全局 AI 模型"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行选择全局模型动作"""
        try:
            # 验证必需参数
            validation_result = self.validate_required_params(context, ["model"])
            if validation_result:
                return validation_result

            model = context.action_data["model"]
            chat_id = context.chat_id

            # 模型配置
            model_info = {
                "opus": {"name": "Claude Opus", "emoji": "🚀", "value": "opus"},
                "sonnet": {"name": "Claude Sonnet", "emoji": "⚡", "value": "sonnet"},
                "haiku": {"name": "Claude Haiku", "emoji": "🔥", "value": "haiku"},
                "default": {"name": "默认模型", "emoji": "🤖", "value": ""},
            }

            if model not in model_info:
                return CardActionResult(
                    success=False,
                    error="Invalid model",
                    message=f"❌ 无效的模型: {model}",
                )

            info = model_info[model]

            # 更新环境变量（仅对当前进程生效）
            # 注意：这只影响当前运行的进程，要永久生效需要修改 .env 文件
            if info["value"]:
                os.environ["CLAUDE_AGENT_MODEL"] = info["value"]
                settings.CLAUDE_AGENT_MODEL = info["value"]
            else:
                # 设置为默认（None）
                os.environ.pop("CLAUDE_AGENT_MODEL", None)
                settings.CLAUDE_AGENT_MODEL = None

            logger.info(f"全局模型已更改为: {model}")

            # 准备确认消息
            emoji = info["emoji"]
            name = info["name"]

            confirmation_message = (
                f"{emoji} **已切换到 {name}**\n\n"
                f"✅ 全局默认模型已更新\n"
                f"📝 所有后续对话将使用此模型\n\n"
                f"💡 提示：\n"
                f"- 当前进程已生效\n"
                f"- 重启服务后将恢复 .env 配置\n"
                f"- 如需永久修改，请更新 .env 文件中的 `CLAUDE_AGENT_MODEL`"
            )

            # 发送确认消息
            send_text_message(chat_id, confirmation_message, markdown=True)

            return CardActionResult(
                success=True,
                need_send_message=False,  # 已经发送了确认消息
                message=f"全局模型已切换到 {name}",
            )

        except Exception as e:
            logger.error(f"选择全局模型失败: {e}", exc_info=True)
            return CardActionResult(
                success=False, error=str(e), message=f"❌ 选择模型失败: {str(e)}"
            )
