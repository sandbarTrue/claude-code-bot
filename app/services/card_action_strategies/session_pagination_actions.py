"""会话列表分页动作策略"""

from app.services.card_action_strategies.base_action import (
    BaseCardActionStrategy,
    CardActionContext,
    CardActionResult,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


class SessionsPagePreviousAction(BaseCardActionStrategy):
    """会话列表上一页动作策略"""

    @property
    def action_type(self) -> str:
        return "sessions_page_previous"

    @property
    def description(self) -> str:
        return "会话列表上一页"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行上一页动作"""
        try:
            # 验证必需参数
            validation_result = self.validate_required_params(
                context, ["page", "page_size", "total"]
            )
            if validation_result:
                return validation_result

            page = context.action_data.get("page")
            page_size = context.action_data.get("page_size")
            total = context.action_data.get("total")

            # 确保参数类型正确
            if not isinstance(page, int) or not isinstance(page_size, int):
                return CardActionResult(
                    success=False,
                    need_send_message=False,
                    error="参数类型错误",
                    message="❌ 翻页失败：参数类型错误",
                )

            from app.services.sessions_service import sessions_service

            # 获取所有会话（从缓存）
            sessions = await sessions_service.get_sessions_list(context.chat_id)

            # 发送指定页的卡片
            await sessions_service.send_sessions_list_card(
                context.chat_id, sessions, page=page, page_size=page_size
            )

            return CardActionResult(
                success=True, need_send_message=False, message="翻页成功"
            )

        except Exception as e:
            logger.error(f"翻页失败: {e}", exc_info=True)
            return CardActionResult(
                success=False, error=str(e), message=f"❌ 翻页失败: {str(e)}"
            )


class SessionsPageNextAction(BaseCardActionStrategy):
    """会话列表下一页动作策略"""

    @property
    def action_type(self) -> str:
        return "sessions_page_next"

    @property
    def description(self) -> str:
        return "会话列表下一页"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行下一页动作"""
        try:
            # 验证必需参数
            validation_result = self.validate_required_params(
                context, ["page", "page_size", "total"]
            )
            if validation_result:
                return validation_result

            page = context.action_data.get("page")
            page_size = context.action_data.get("page_size")
            total = context.action_data.get("total")

            # 确保参数类型正确
            if not isinstance(page, int) or not isinstance(page_size, int):
                return CardActionResult(
                    success=False,
                    need_send_message=False,
                    error="参数类型错误",
                    message="❌ 翻页失败：参数类型错误",
                )

            from app.services.sessions_service import sessions_service

            # 获取所有会话（从缓存）
            sessions = await sessions_service.get_sessions_list(context.chat_id)

            # 发送指定页的卡片
            await sessions_service.send_sessions_list_card(
                context.chat_id, sessions, page=page, page_size=page_size
            )

            return CardActionResult(
                success=True, need_send_message=False, message="翻页成功"
            )

        except Exception as e:
            logger.error(f"翻页失败: {e}", exc_info=True)
            return CardActionResult(
                success=False, error=str(e), message=f"❌ 翻页失败: {str(e)}"
            )
