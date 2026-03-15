"""Add to workspace action strategy."""

from app.handler.card_action_handler import _handle_add_to_workspace
from app.services.card_action_strategies.base_action import (
    BaseCardActionStrategy,
    CardActionContext,
    CardActionResult,
)
from app.services.card_action_strategies.validators import CardActionValidator
from app.utils.logger import get_logger

logger = get_logger(__name__)


class AddToWorkspaceAction(BaseCardActionStrategy):
    """添加到工作空间动作策略"""

    @property
    def action_type(self) -> str:
        return "add_to_workspace"

    @property
    def description(self) -> str:
        return "添加到工作空间"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行添加到工作空间动作"""
        try:
            # 验证必需参数
            validation_result = self.validate_required_params(
                context, ["path", "user_id"]
            )
            if validation_result:
                return validation_result

            path = context.action_data["path"]
            user_id = context.action_data["user_id"]

            # 执行添加到工作空间
            await _handle_add_to_workspace(context.chat_id, path, user_id)

            return CardActionResult(
                success=True,
                need_send_message=False,  # 处理函数已发送消息
                message="已添加到工作空间",
            )

        except Exception as e:
            logger.error(f"添加到工作空间失败: {e}", exc_info=True)
            return CardActionResult(
                success=False, error=str(e), message=f"❌ 添加到工作空间失败: {str(e)}"
            )
