import asyncio
import json
from collections import defaultdict
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.client.lark_http_api import send_interactive_card
from app.ui.cards.tool_approval_card import build_tool_confirmation_card
from app.services.agent_approval_models import (
    ApprovalDecision,
    ToolApprovalDecision,
    ToolApprovalRequest,
)
from app.services.session_manager import context_variable
from app.utils.logger import get_logger

logger = get_logger(__name__)


class CommandReply(Enum):
    APPROVE = "approve"
    DENY = "deny"
    ASK = "ask"


common_deny_command = {
    "hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": f"需要更多信息",
    }
}


class UserCommandReply(BaseModel):
    reply: CommandReply = Field(..., description="允许类型")
    deny_reason: Optional[str] = Field("", description="拒绝理由")

    def to_decision(self) -> ToolApprovalDecision:
        if self.reply == CommandReply.APPROVE:
            return ToolApprovalDecision(decision=ApprovalDecision.allow)
        if self.reply == CommandReply.DENY:
            return ToolApprovalDecision(
                decision=ApprovalDecision.deny, reason=self.deny_reason or ""
            )
        return ToolApprovalDecision(
            decision=ApprovalDecision.deny, reason="需要更多信息"
        )

    def to_reason(self):
        """兼容旧 Claude SDK hookSpecificOutput 协议（将逐步移除）。"""
        if self.reply == CommandReply.APPROVE:
            return {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "allow",
                }
            }
        elif self.reply == CommandReply.DENY and self.deny_reason:
            return {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": self.deny_reason,
                }
            }
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
            }
        }


class HooksService:
    """Hooks处理服务"""

    def __init__(self):
        self.session_manager = context_variable
        self._chat_wait_event: Dict[str, asyncio.Event] = defaultdict(asyncio.Event)
        self._chat_wait_result: Dict[str, UserCommandReply] = {}
        self._tool_request: Dict[str, ToolApprovalRequest] = {}
        # 新增：多问题收集相关数据结构
        self._question_wait_event: Dict[str, asyncio.Event] = defaultdict(asyncio.Event)
        self._question_collected_data: Dict[str, Dict[str, Any]] = {}
        self._questions: Dict[str, Dict[str, Any]] = {}
        self._answers: Dict[str, Any] = {}

    def get_tool_context(self, tool_use_id: str) -> ToolApprovalRequest:
        return self._tool_request[tool_use_id]

    def set_tool_request(self, tool_request: ToolApprovalRequest):
        self._tool_request[tool_request.tool_call_id] = tool_request

    def set_questions(self, tool_use_id, questions):
        self._questions[tool_use_id] = questions

    def set_answers(self, answers):
        self._answers.update(answers)

    def get_answer(self, question):
        answer = self._answers[question]
        del self._answers[question]
        return answer

    def get_questions(self, tool_use_id):
        return self._questions.get(tool_use_id, [])

    def send_tool_confirmation_card(
        self,
        chat_id: str,
        user_id: str,
        tool_use_id: str,
        tool_name: str,
        tool_input: Dict[str, Any],
        is_dangerous: bool = False,
    ):
        """发送工具确认卡片"""
        try:
            card_content = build_tool_confirmation_card(
                chat_id=chat_id,
                expected_user_id=user_id,
                tool_use_id=tool_use_id,
                tool_name=tool_name,
                tool_input=tool_input,
                is_dangerous=is_dangerous,
            )
            send_interactive_card(chat_id, card_content)
            logger.info(
                f"已发送工具确认卡片 - tool_use_id: {tool_use_id}, Tool: {tool_name}"
            )
        except Exception as e:
            logger.error(f"发送工具确认卡片失败: {e}", exc_info=True)

    async def wait_for_tool_approval(self, tool_use_id: str) -> ToolApprovalDecision:
        """等待用户对工具调用的允许/拒绝（中立返回）。"""
        reply = await self.wait_for_user_decision(tool_use_id)
        return reply.to_decision()

    async def wait_for_user_decision(self, tool_use_id: str) -> UserCommandReply:
        """等待用户决策"""
        try:
            logger.info(f"开始等待用户决策 - tool_use_id: {tool_use_id}")

            # 创建决策事件
            decision_event = asyncio.Event()
            self._chat_wait_event[tool_use_id] = decision_event

            # 等待用户决策，设置超时时间
            try:
                await decision_event.wait()
            except asyncio.TimeoutError:
                logger.warning(f"用户决策超时 - tool_use_id: {tool_use_id}")
                return UserCommandReply(
                    reply=CommandReply.DENY, deny_reason="用户决策超时"
                )
        except Exception as e:
            logger.error(
                f"等待用户决策失败: tool_use_id {tool_use_id}, {e} ", exc_info=True
            )
            return UserCommandReply(reply=CommandReply.DENY, deny_reason="解析决策失败")

        return self._chat_wait_result.get(tool_use_id)

    def handle_tool_use_reply(self, tool_use_id: str, decision: UserCommandReply):
        """处理用户对工具的批准/拒绝"""
        try:
            logger.info(
                f"开始处理用户工具决策 - tool_use_id: {tool_use_id}, Decision: {decision}"
            )

            if tool_use_id not in self._chat_wait_event:
                logger.warning(
                    f"未找到用户的待处理决策 - tool_use_id: {tool_use_id}, 可用决策: {list(self._chat_wait_event.keys())}"
                )
                return False

            # 设置决策结果
            decision_event = self._chat_wait_event[tool_use_id]
            self._chat_wait_result[tool_use_id] = decision
            logger.info(
                f"已设置决策结果 - tool_use_id: {tool_use_id}, 决策结果: {decision}"
            )
            # 触发事件
            decision_event.set()
            logger.info(
                f"用户工具决策事件已触发 - tool_use_id: {tool_use_id}, Decision: {decision}"
            )
            return True
        except Exception as e:
            logger.error(f"处理用户工具决策失败: {e}", exc_info=True)
            return False

    async def wait_for_question_responses(self, tool_use_id: str) -> Dict[str, Any]:
        """等待用户问题响应（无超时版本）"""
        try:
            logger.info(f"开始等待用户问题响应 - tool_use_id: {tool_use_id}")

            # 创建等待事件
            wait_event = asyncio.Event()
            self._question_wait_event[tool_use_id] = wait_event

            # 无限期等待（根据用户需求，无超时）
            await wait_event.wait()

            # 获取收集到的数据
            collected_data = self._question_collected_data.get(tool_use_id, {})
            logger.info(
                f"用户问题响应收集完成 - tool_use_id: {tool_use_id}, data: {collected_data}"
            )

            return collected_data

        except Exception as e:
            logger.error(f"等待用户问题响应失败: {e}", exc_info=True)
            return {}

    def get_question_collected_data(self, tool_use_id: str) -> Dict[str, Any]:
        return self._question_collected_data.get(tool_use_id, {})

    def handle_question_responses(
        self, tool_use_id: str, collected_data: Dict[str, Any]
    ):
        """处理用户问题响应完成"""
        try:
            logger.info(
                f"处理用户问题响应完成 - tool_use_id: {tool_use_id}, data: {collected_data}"
            )

            # 保存收集到的数据
            self._question_collected_data[tool_use_id] = collected_data

            # 触发等待事件
            if tool_use_id in self._question_wait_event:
                self._question_wait_event[tool_use_id].set()
                logger.info(f"用户问题响应事件已触发 - tool_use_id: {tool_use_id}")

        except Exception as e:
            logger.error(f"处理用户问题响应失败: {e}", exc_info=True)

    async def send_form_question_card(
        self,
        chat_id: str,
        user_id: str,
        questions: List[Dict[str, Any]],
        tool_use_id: str,
    ):
        """发送表单问题卡片（一次性收集所有问题）"""
        try:
            logger.info(
                f"发送表单问题卡片 - chat_id: {chat_id}, questions: {len(questions)}, tool_use_id: {tool_use_id}"
            )

            # 构建表单元素
            form_elements = []

            # 为每个问题创建表单字段
            for idx, question in enumerate(questions):
                # 创建列布局
                column_elements = []

                # 问题标题
                question_header = question.get("header", "")
                question_description = question.get("question", "")
                column_elements.append(
                    {
                        "tag": "div",
                        "text": {
                            "tag": "lark_md",
                            "content": f"**{question_header}**: {question_description}",
                        },
                    }
                )

                # 根据问题类型添加输入组件
                has_options = bool(question.get("options"))
                is_multi_select = question.get("multiSelect", False)

                if has_options:
                    # 选项输入
                    options = []
                    for option in question["options"]:
                        option_label = option.get("label", "")
                        option_description = option.get("description", "")

                        option_text = option_label
                        if option_description:
                            option_text += f" ({option_description})"

                        options.append(
                            {
                                "text": {"tag": "plain_text", "content": option_text},
                                "value": option_label,
                            }
                        )

                    # 选择组件
                    select_type = (
                        "multi_select_static" if is_multi_select else "select_static"
                    )
                    placeholder_text = (
                        "请选择一个或多个选项" if is_multi_select else "请选择一个选项"
                    )

                    column_elements.append(
                        {
                            "tag": select_type,
                            "placeholder": {
                                "tag": "plain_text",
                                "content": placeholder_text,
                            },
                            "options": options,
                            "name": f"answer_{idx}",
                        }
                    )
                else:
                    # 文本输入
                    column_elements.append(
                        {
                            "tag": "input",
                            "type": "text",
                            "placeholder": {
                                "tag": "plain_text",
                                "content": "请输入您的回答...",
                            },
                            "name": f"answer_{idx}",
                        }
                    )

                supplement_placeholder = question.get(
                    "supplementPlaceholder", "请补充说明（可选）"
                )
                column_elements.append(
                    {
                        "tag": "input",
                        "type": "text",
                        "placeholder": {
                            "tag": "plain_text",
                            "content": supplement_placeholder,
                        },
                        "name": f"supplement_{idx}",
                    }
                )

                # 添加到表单元素（使用列布局）
                form_elements.append(
                    {
                        "tag": "column_set",
                        "columns": [{"tag": "column", "elements": column_elements}],
                    }
                )

                # 添加分隔线（除了最后一个问题）
                if idx < len(questions) - 1:
                    form_elements.append({"tag": "hr"})

            form_elements.append(
                {
                    "tag": "button",
                    "action_type": "form_submit",
                    "name": "submit",
                    "text": {"content": "提交答案", "tag": "lark_md"},
                    "value": {
                        "action": "collect_form_answers",
                        "total_questions": len(questions),
                        "tool_use_id": tool_use_id,
                    },
                    "type": "primary",
                }
            )
            # 构建卡片内容
            card_content = {
                "config": {"wide_screen_mode": True, "enable_forward": True},
                "header": {
                    "title": {
                        "tag": "plain_text",
                        "content": f"问题收集 共({len(questions)}个问题)",
                    },
                    "template": "blue",
                },
                "elements": [
                    {
                        "tag": "markdown",
                        "content": f"<at id={user_id}></at> **请回答以下问题：** ",
                    },
                    {"tag": "hr"},
                    {
                        "tag": "form",
                        "elements": form_elements,
                        "name": "questions_form",
                    },
                ],
            }

            # 发送卡片
            send_interactive_card(chat_id, card_content)
            logger.info(f"表单问题卡片发送成功 - tool_use_id: {tool_use_id}")

        except Exception as e:
            logger.error(f"发送表单问题卡片失败: {e}", exc_info=True)


# 全局服务实例
hooks_service = HooksService()
