"""Switch mode action strategy."""

from app.client.lark_http_api import send_text_message
from app.services.card_action_strategies.base_action import (
    BaseCardActionStrategy,
    CardActionContext,
    CardActionResult,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


class SwitchModeAction(BaseCardActionStrategy):
    """切换模式动作策略"""

    @property
    def action_type(self) -> str:
        return "switch_mode"

    @property
    def description(self) -> str:
        return "切换 Agent 权限模式"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行切换模式动作"""
        try:
            # 验证必需参数
            validation_result = self.validate_required_params(context, ["mode"])
            if validation_result:
                return validation_result

            mode = context.action_data["mode"]
            chat_id = context.chat_id

            # 延迟导入避免循环依赖
            from app.client.agent_client_facade import agent_client

            # 切换模式
            await agent_client.set_permission_mode(chat_id, mode)

            # 获取模式中文名称
            mode_names = {
                "default": "默认模式",
                "acceptEdits": "接受编辑模式",
                "plan": "计划模式",
                "bypassPermissions": "绕过权限模式",
            }
            mode_name = mode_names.get(mode, mode)

            # 发送确认消息
            send_text_message(chat_id, f"✅ 已切换到 {mode_name}")

            return CardActionResult(
                success=True,
                need_send_message=False,  # 已经发送了确认消息
                message=f"模式已切换到 {mode_name}",
            )

        except Exception as e:
            logger.error(f"切换模式失败: {e}", exc_info=True)
            return CardActionResult(
                success=False, error=str(e), message=f"❌ 切换模式失败: {str(e)}"
            )
