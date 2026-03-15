"""Approve tool action strategy."""

from app.services.card_action_strategies.base_action import (
    BaseCardActionStrategy,
    CardActionContext,
    CardActionResult,
)
from app.services.hooks_service import CommandReply, UserCommandReply, hooks_service
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ApproveToolAction(BaseCardActionStrategy):
    """批准工具执行动作策略"""

    @property
    def action_type(self) -> str:
        return "approve_tool"

    @property
    def description(self) -> str:
        return "批准工具执行"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行批准工具动作"""
        try:
            # 验证必需参数
            validation_result = self.validate_required_params(context, ["tool_use_id"])
            if validation_result:
                return validation_result

            tool_use_id = context.action_data["tool_use_id"]
            expected_user_id = context.action_data.get("expected_user_id")

            if expected_user_id and context.user_id and context.user_id != expected_user_id:
                logger.warning(
                    "Unauthorized tool approval click - tool_use_id=%s clicker=%s expected=%s",
                    tool_use_id,
                    context.user_id,
                    expected_user_id,
                )
                return CardActionResult(
                    success=False,
                    need_send_message=True,
                    message="❌ 你无权操作该审批按钮",
                )

            # 处理工具批准
            hooks_service.handle_tool_use_reply(
                tool_use_id, UserCommandReply(reply=CommandReply.APPROVE)
            )

            return CardActionResult(
                success=True,
                need_send_message=False,  # 不需要发送消息，由hooks_service处理
                message="工具执行已批准",
            )

        except Exception as e:
            logger.error(f"批准工具执行失败: {e}", exc_info=True)
            return CardActionResult(
                success=False, error=str(e), message=f"❌ 批准工具执行失败: {str(e)}"
            )
