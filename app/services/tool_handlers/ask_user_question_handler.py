"""
AskUserQuestion 工具处理器
"""

from typing import Any, Dict

from claude_agent_sdk import HookContext

from .base import ToolHandlerBase


class AskUserQuestionToolHandler(ToolHandlerBase):
    """AskUserQuestion 工具处理器"""

    async def handle(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理 AskUserQuestion 工具执行请求"""
        try:
            self.logger.info(f"处理 AskUserQuestion 工具: {input_data}")

            # 获取工具请求
            tool_request = await self.get_tool_request()

            # 获取问题列表
            questions = input_data.get("tool_input", {}).get("questions", [])
            if not questions:
                raise ValueError("问题列表为空")

            # 设置问题
            from app.services.hooks_service import hooks_service

            hooks_service.set_questions(self.tool_use_id, questions)
            self.logger.info(f"使用表单模式收集问题 - 问题数量: {len(questions)}")

            # 发送表单问题卡片
            await hooks_service.send_form_question_card(
                chat_id=tool_request.chat_id,
                user_id=tool_request.user_id,
                questions=questions,
                tool_use_id=self.tool_use_id,
            )

            # 等待用户回答
            collected_data = await hooks_service.wait_for_question_responses(
                self.tool_use_id
            )

            # 构建返回数据
            updated_input = {
                "questions": questions,
                "answers": collected_data,
            }

            hooks_service.set_answers(collected_data)
            self.logger.info(f"AskUserQuestion 数据收集完成: {updated_input}")

            return {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "allow",
                    "updatedInput": {
                        **input_data.get("tool_input", {}),
                        "answers": collected_data,
                    },
                }
            }

        except Exception as e:
            return await self.handle_error(e, "AskUserQuestion 工具处理失败")
