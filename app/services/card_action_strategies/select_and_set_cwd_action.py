"""Select and set CWD action strategy."""

import os

from app.config import settings
from app.services.card_action_strategies.base_action import (
    BaseCardActionStrategy,
    CardActionContext,
    CardActionResult,
)
from app.services.card_action_strategies.validators import CardActionValidator
from app.utils.logger import get_logger

logger = get_logger(__name__)


class SelectAndSetCwdAction(BaseCardActionStrategy):
    """选择并设置工作目录动作策略"""

    @property
    def action_type(self) -> str:
        return "select_and_set_cwd"

    @property
    def description(self) -> str:
        return "选择并设置工作目录"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行选择并设置工作目录动作"""
        try:
            # 验证必需参数
            validation_result = self.validate_required_params(
                context, ["path", "user_id"]
            )
            if validation_result:
                return validation_result

            selected_path = context.action_data["path"]
            user_id = context.action_data["user_id"]

            # 验证用户权限
            permission_result = CardActionValidator.validate_user_permission(
                user_id, context.chat_id
            )
            if permission_result:
                return permission_result

            # 验证路径存在
            path_result = CardActionValidator.validate_path_exists(
                selected_path, context.chat_id
            )
            if path_result:
                return path_result

            # 更新会话工作目录
            from app.client.agent_client_facade import agent_client

            await agent_client.ensure_chat_session(context.chat_id)
            result = await agent_client.update_workspace(context.chat_id, cwd=selected_path)
            success = bool(result and result.recreated)

            if success:
                return CardActionResult(
                    success=True,
                    message=f"✅ 工作目录已设置为: {selected_path}\n\n您可以开始发送指令了。",
                    need_send_message=True,
                )
            else:
                return CardActionResult(
                    success=False,
                    message=f"❌ 设置工作目录失败，请稍后重试",
                    need_send_message=True,
                )

        except Exception as e:
            logger.error(f"设置工作目录失败: {e}", exc_info=True)
            return CardActionResult(
                success=False,
                error=str(e),
                message=f"❌ 设置工作目录时出现错误: {str(e)}",
            )
