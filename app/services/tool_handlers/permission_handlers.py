"""
权限处理器实现
"""

from typing import Any, Dict

from claude_agent_sdk import (
    PermissionResultAllow,
    PermissionUpdate,
    ToolPermissionContext,
)

from app.services.hooks_service import hooks_service
from app.utils.logger import get_logger

from .base import PermissionHandlerBase

logger = get_logger(__name__)


class ExitPlanPermissionHandler(PermissionHandlerBase):
    """ExitPlan 权限处理器"""

    def __init__(self):
        super().__init__("ExitPlanMode")

    async def handle_permission(
        self, input_params: Dict[str, Any], context: ToolPermissionContext
    ) -> PermissionResultAllow:
        """处理 ExitPlan 权限请求"""
        logger.info(f"处理 ExitPlan 权限: {input_params}")

        # ExitPlan 直接允许，并设置会话编辑权限
        return PermissionResultAllow(
            updated_input=input_params,
            updated_permissions=[
                PermissionUpdate(
                    mode="acceptEdits", type="setMode", destination="session"
                )
            ],
        )


class AskUserQuestionPermissionHandler(PermissionHandlerBase):
    """AskUserQuestion 权限处理器"""

    def __init__(self):
        super().__init__("AskUserQuestion")

    async def handle_permission(
        self, input_params: Dict[str, Any], context: ToolPermissionContext
    ) -> PermissionResultAllow:
        """处理 AskUserQuestion 权限请求"""
        logger.info(f"处理 AskUserQuestion 权限: {input_params}")

        # 构建包含答案的输入参数
        questions = input_params.get("questions", [])
        answers = {}

        for question in questions:
            question_text = question.get("question", "")
            if question_text:
                answer = hooks_service.get_answer(question_text)
                if answer:
                    answers[question_text] = answer

        updated_input = {**input_params, "answers": answers}

        return self._build_permission_result(updated_input, context)


class DefaultPermissionHandler(PermissionHandlerBase):
    """默认权限处理器 - 处理所有未特殊处理的工具"""

    def __init__(self):
        super().__init__("default")

    async def handle_permission(
        self, input_params: Dict[str, Any], context: ToolPermissionContext
    ) -> PermissionResultAllow:
        """默认权限处理 - 直接允许并传递原始参数"""
        logger.info(f"使用默认权限处理器处理: {input_params}")

        return self._build_permission_result(input_params, context)
