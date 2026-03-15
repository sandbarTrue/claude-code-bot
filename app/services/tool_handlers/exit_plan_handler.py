"""
ExitPlanMode 工具处理器
"""

from typing import Any, Dict

from claude_agent_sdk import HookContext, PermissionMode

from app.client.lark_http_api import send_text_message

from ..hooks_service import hooks_service
from .base import ToolHandlerBase


class ExitPlanModeToolHandler(ToolHandlerBase):
    """ExitPlanMode 工具处理器"""

    async def handle(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理 ExitPlanMode 工具执行请求"""
        try:
            self.logger.info(f"处理 ExitPlanMode 工具: {input_data}")

            # 获取工具请求
            tool_request = await self.get_tool_request()

            # 发送计划内容
            plan_content = input_data.get("tool_input", {}).get("plan", "")
            if plan_content:
                send_text_message(tool_request.chat_id, plan_content, markdown=True)

            # 发送确认卡片
            await self.send_confirmation_card(is_dangerous=False)

            reply = await hooks_service.wait_for_user_decision(self.tool_use_id)
            if reply.reply == "approve":
                from app.client.agent_client_facade import agent_client

                await agent_client.set_permission_mode(tool_request.chat_id, "acceptEdits")
                send_text_message(
                    chat_id=tool_request.chat_id, text="✅ 已切换到 acceptEdits 模式"
                )
            self.logger.info(f"ExitPlanMode 工具决策结果: {reply}")
            return reply.to_reason()

        except Exception as e:
            return await self.handle_error(e, "ExitPlanMode 工具处理失败")
