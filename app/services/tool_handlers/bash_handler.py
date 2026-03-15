"""
Bash 工具处理器
"""

from typing import Any, Dict

from claude_agent_sdk import HookContext

from ..hooks_service import hooks_service
from .base import ToolHandlerBase


class BashToolHandler(ToolHandlerBase):
    """Bash 工具处理器"""

    async def handle(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理 Bash 工具执行请求"""
        try:
            self.logger.info(f"处理 Bash 工具: {input_data}")

            # 发送确认卡片
            await self.send_confirmation_card(is_dangerous=False)

            # 等待用户决策
            reply = await hooks_service.wait_for_user_decision(self.tool_use_id)

            self.logger.info(f"Bash 工具决策结果: {reply}")
            return reply.to_reason()

        except Exception as e:
            return await self.handle_error(e, "Bash 工具处理失败")
