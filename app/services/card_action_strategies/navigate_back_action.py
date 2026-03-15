"""Navigate back action strategy."""

import os

from app.services.card_action_strategies.base_action import (
    BaseCardActionStrategy,
    CardActionContext,
    CardActionResult,
)
from app.services.card_action_strategies.validators import CardActionValidator
from app.utils.logger import get_logger

logger = get_logger(__name__)


class NavigateBackAction(BaseCardActionStrategy):
    """返回上级目录动作策略"""

    @property
    def action_type(self) -> str:
        return "navigate_back"

    @property
    def description(self) -> str:
        return "返回上级目录"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行返回上级目录动作"""
        try:
            # 验证必需参数
            validation_result = self.validate_required_params(
                context, ["current_path", "user_id"]
            )
            if validation_result:
                return validation_result

            current_path = context.action_data["current_path"]
            user_id = context.action_data["user_id"]

            # 获取父目录
            parent_path = os.path.dirname(current_path)

            # 路径访问验证
            from app.services.message_service import message_service

            if not message_service._validate_path_access(
                context.chat_id, parent_path, user_id
            ):
                return CardActionResult(
                    success=False,
                    need_send_message=False,  # 验证方法已发送消息
                    error="路径访问验证失败",
                )

            # 执行浏览父目录
            await message_service._handle_browse_directory(
                context.chat_id, parent_path, user_id
            )

            return CardActionResult(
                success=True,
                need_send_message=False,  # 浏览目录方法已发送卡片
                message="返回上级目录成功",
            )

        except Exception as e:
            logger.error(f"返回上级目录失败: {e}", exc_info=True)
            return CardActionResult(
                success=False, error=str(e), message=f"❌ 返回上级目录失败: {str(e)}"
            )
