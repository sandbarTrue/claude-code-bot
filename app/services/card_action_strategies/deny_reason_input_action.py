"""Deny reason input action strategy."""

from app.services.card_action_strategies.base_action import (
    BaseCardActionStrategy,
    CardActionContext,
    CardActionResult,
)
from app.services.hooks_service import CommandReply, UserCommandReply, hooks_service
from app.utils.logger import get_logger

logger = get_logger(__name__)


class DenyReasonInputAction(BaseCardActionStrategy):
    """带理由拒绝工具执行动作策略"""

    @property
    def action_type(self) -> str:
        return "deny_reason_input"

    @property
    def description(self) -> str:
        return "带理由拒绝工具执行"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行带理由拒绝工具动作"""
        try:
            # 验证必需参数
            validation_result = self.validate_required_params(context, ["tool_use_id"])
            if validation_result:
                return validation_result

            tool_use_id = context.action_data["tool_use_id"]
            expected_user_id = context.action_data.get("expected_user_id")

            if expected_user_id and context.user_id and context.user_id != expected_user_id:
                logger.warning(
                    "Unauthorized deny-reason click - tool_use_id=%s clicker=%s expected=%s",
                    tool_use_id,
                    context.user_id,
                    expected_user_id,
                )
                return CardActionResult(
                    success=False,
                    need_send_message=True,
                    message="❌ 你无权操作该审批按钮",
                )

            # 获取拒绝理由
            deny_reason = (
                context.action.input_value
                if hasattr(context.action, "input_value")
                else None
            )

            # 处理带理由的工具拒绝
            hooks_service.handle_tool_use_reply(
                tool_use_id,
                UserCommandReply(reply=CommandReply.DENY, deny_reason=deny_reason),
            )

            return CardActionResult(
                success=True,
                need_send_message=False,  # 不需要发送消息，由hooks_service处理
                message="工具执行已拒绝",
            )

        except Exception as e:
            logger.error(f"带理由拒绝工具执行失败: {e}", exc_info=True)
            return CardActionResult(
                success=False, error=str(e), message=f"❌ 拒绝工具执行失败: {str(e)}"
            )
