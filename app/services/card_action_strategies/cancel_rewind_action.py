"""Cancel rewind action - 取消撤回操作"""

from app.client.lark_http_api import send_text_message
from app.services.card_action_strategies.base_action import (
    BaseCardActionStrategy,
    CardActionContext,
    CardActionResult,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


class CancelRewindAction(BaseCardActionStrategy):
    """取消撤回动作策略"""

    @property
    def action_type(self) -> str:
        return "cancel_rewind"

    @property
    def description(self) -> str:
        return "取消撤回操作"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行取消撤回动作"""
        try:
            chat_id = context.chat_id

            logger.info(f"用户取消撤回操作 - Chat: {chat_id}")

            # 发送取消消息
            send_text_message(chat_id, "🚫 已取消撤回操作")

            return CardActionResult(
                success=True,
                need_send_message=False,  # 已发送消息
                message="已取消撤回操作",
            )

        except Exception as e:
            logger.error(
                f"取消撤回操作失败 - Chat: {context.chat_id}, Error: {e}", exc_info=True
            )
            return CardActionResult(
                success=False, error=str(e), message=f"❌ 取消操作失败: {str(e)}"
            )
