"""Remove from workspace action strategy."""

from app.handler.card_action_handler import _handle_remove_from_workspace
from app.services.card_action_strategies.base_action import (
    BaseCardActionStrategy,
    CardActionContext,
    CardActionResult,
)
from app.services.card_action_strategies.validators import CardActionValidator
from app.utils.logger import get_logger

logger = get_logger(__name__)


class RemoveFromWorkspaceAction(BaseCardActionStrategy):
    """从工作空间移除动作策略"""

    @property
    def action_type(self) -> str:
        return "remove_from_workspace"

    @property
    def description(self) -> str:
        return "从工作空间移除"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行从工作空间移除动作"""
        try:
            # 验证必需参数
            validation_result = self.validate_required_params(
                context, ["path", "user_id"]
            )
            if validation_result:
                return validation_result

            path = context.action_data["path"]
            user_id = context.action_data["user_id"]

            # 执行从工作空间移除
            await _handle_remove_from_workspace(context.chat_id, path, user_id)

            return CardActionResult(
                success=True,
                need_send_message=False,  # 处理函数已发送消息
                message="已从工作空间移除",
            )

        except Exception as e:
            logger.error(f"从工作空间移除失败: {e}", exc_info=True)
            return CardActionResult(
                success=False, error=str(e), message=f"❌ 从工作空间移除失败: {str(e)}"
            )
