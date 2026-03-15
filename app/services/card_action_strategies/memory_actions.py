"""
Memory 相关的卡片动作策略
"""

from app.client.lark_http_api import send_text_message
from app.services.card_action_strategies.base_action import (
    BaseCardActionStrategy,
    CardActionContext,
    CardActionResult,
)
from app.services.notes_service import notes_service
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ConfirmMemoryAllAction(BaseCardActionStrategy):
    """批准所有记忆动作"""

    @property
    def action_type(self) -> str:
        return "confirm_memory_all"

    @property
    def description(self) -> str:
        return "批准所有候选记忆"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        try:
            validation = self.validate_required_params(
                context, ["confirmation_id", "user_id"]
            )
            if validation:
                return validation

            confirmation_id = context.action_data["confirmation_id"]
            user_id = context.action_data["user_id"]

            # 批准所有记忆
            result = await notes_service.confirm_memory(
                confirmation_id=confirmation_id,
                user_id=user_id,
                approved_indices=None,  # None 表示全部批准
                modifications=None,
            )

            return CardActionResult(
                success=True, message=f"✅ 已保存 {result['saved_count']} 条记忆"
            )

        except Exception as e:
            logger.error(f"批准记忆失败: {e}", exc_info=True)
            return CardActionResult(success=False, message=f"❌ 批准记忆失败: {str(e)}")


class RejectMemoryAllAction(BaseCardActionStrategy):
    """拒绝所有记忆动作"""

    @property
    def action_type(self) -> str:
        return "reject_memory_all"

    @property
    def description(self) -> str:
        return "拒绝所有候选记忆"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        try:
            validation = self.validate_required_params(
                context, ["confirmation_id", "user_id"]
            )
            if validation:
                return validation

            confirmation_id = context.action_data["confirmation_id"]
            user_id = context.action_data["user_id"]

            # 拒绝所有 = 不批准任何记忆
            # 直接清理确认请求
            await notes_service.cancel_confirmation(
                confirmation_id=confirmation_id, user_id=user_id
            )

            return CardActionResult(success=True, message="已忽略所有候选记忆")

        except Exception as e:
            logger.error(f"拒绝记忆失败: {e}", exc_info=True)
            return CardActionResult(success=False, message=f"❌ 操作失败: {str(e)}")


class ConfirmMemorySingleAction(BaseCardActionStrategy):
    """批准单个记忆动作"""

    @property
    def action_type(self) -> str:
        return "confirm_memory_single"

    @property
    def description(self) -> str:
        return "批准单个候选记忆"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        try:
            validation = self.validate_required_params(
                context, ["confirmation_id", "memory_index"]
            )
            if validation:
                return validation

            confirmation_id = context.action_data["confirmation_id"]
            memory_index = int(context.action_data["memory_index"])
            user_id = context.action_data.get("user_id", context.user_id)

            # 批准单个记忆
            result = await notes_service.confirm_memory(
                confirmation_id=confirmation_id,
                user_id=user_id,
                approved_indices=[memory_index],
                modifications=None,
            )

            return CardActionResult(success=True, message=f"✅ 已保存 1 条记忆")

        except Exception as e:
            logger.error(f"批准单个记忆失败: {e}", exc_info=True)
            return CardActionResult(success=False, message=f"❌ 操作失败: {str(e)}")


class RejectMemorySingleAction(BaseCardActionStrategy):
    """拒绝单个记忆动作"""

    @property
    def action_type(self) -> str:
        return "reject_memory_single"

    @property
    def description(self) -> str:
        return "忽略单个候选记忆"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        try:
            # 单个拒绝实际上不做什么,因为用户可能只是不想保存这一条
            # 但其他的还想保存
            # 所以这个动作暂时只是返回成功
            return CardActionResult(success=True, message="已忽略该记忆")

        except Exception as e:
            logger.error(f"忽略记忆失败: {e}", exc_info=True)
            return CardActionResult(success=False, message=f"❌ 操作失败: {str(e)}")
