"""Browse directory action strategy."""

from app.services.card_action_strategies.base_action import (
    BaseCardActionStrategy,
    CardActionContext,
    CardActionResult,
)
from app.services.card_action_strategies.validators import CardActionValidator
from app.utils.logger import get_logger

logger = get_logger(__name__)


class BrowseDirectoryAction(BaseCardActionStrategy):
    """浏览目录动作策略"""

    @property
    def action_type(self) -> str:
        return "browse_directory"

    @property
    def description(self) -> str:
        return "浏览指定目录"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行浏览目录动作"""
        try:
            # 验证必需参数
            validation_result = self.validate_required_params(
                context, ["path", "user_id"]
            )
            if validation_result:
                return validation_result

            target_path = context.action_data["path"]
            user_id = context.action_data["user_id"]

            # 路径访问验证
            from app.services.message_service import message_service

            if not message_service._validate_path_access(
                context.chat_id, target_path, user_id
            ):
                return CardActionResult(
                    success=False,
                    need_send_message=False,  # 验证方法已发送消息
                    error="路径访问验证失败",
                )

            # 执行浏览目录
            await message_service._handle_browse_directory(
                context.chat_id, target_path, user_id
            )

            return CardActionResult(
                success=True,
                need_send_message=False,  # 浏览目录方法已发送卡片
                message="目录浏览成功",
            )

        except Exception as e:
            logger.error(f"浏览目录失败: {e}", exc_info=True)
            return CardActionResult(
                success=False, error=str(e), message=f"❌ 浏览目录失败: {str(e)}"
            )
