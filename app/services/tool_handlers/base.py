"""
工具处理器基础类
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from claude_agent_sdk import (
    HookContext,
    PermissionResultAllow,
    PermissionResultDeny,
    PermissionUpdate,
    ToolPermissionContext,
)
from claude_agent_sdk.types import PermissionRuleValue

from app.services.agent_approval_models import ToolApprovalRequest
from app.services.hooks_service import common_deny_command, hooks_service
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ToolHandlerBase(ABC):
    """工具处理器基类，封装通用逻辑"""

    def __init__(self, tool_use_id: str, context: HookContext):
        self.tool_use_id = tool_use_id
        self.context = context
        self._tool_request = None
        self.logger = get_logger(self.__class__.__name__)

    async def get_tool_request(self) -> Optional[ToolApprovalRequest]:
        """获取工具请求上下文"""
        if not self._tool_request:
            self._tool_request = hooks_service.get_tool_context(self.tool_use_id)
        return self._tool_request

    async def send_confirmation_card(
        self, is_dangerous: bool = False, tool_input: Dict = None
    ):
        """发送工具确认卡片"""
        tool_request = await self.get_tool_request()
        if not tool_request:
            raise ValueError("无法获取工具请求上下文")

        hooks_service.send_tool_confirmation_card(
            chat_id=tool_request.chat_id,
            tool_use_id=self.tool_use_id,
            tool_name=tool_request.tool_name,
            tool_input=tool_input or {},
            is_dangerous=is_dangerous,
            user_id=tool_request.user_id,
        )

    async def handle_error(self, error: Exception, error_msg: str) -> Dict[str, Any]:
        """统一错误处理"""
        logger.error(f"{error_msg}: {error}", exc_info=True)
        return common_deny_command

    @abstractmethod
    async def handle(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理工具请求 - 子类必须实现"""
        pass


class PermissionHandlerBase(ABC):
    """权限处理器基类，用于处理工具权限逻辑"""

    def __init__(self, tool_name: str):
        self.tool_name = tool_name

    @abstractmethod
    async def handle_permission(
        self, input_params: Dict[str, Any], context: ToolPermissionContext
    ) -> PermissionResultAllow:
        """处理权限请求 - 子类必须实现"""
        pass

    def _build_permission_result(
        self, updated_input: Dict[str, Any], context: ToolPermissionContext
    ) -> PermissionResultAllow:
        updates = []
        for suggestion in context.suggestions:
            update = PermissionUpdate(**suggestion)
            if suggestion.get("rules"):
                update.rules = [
                    PermissionRuleValue(
                        tool_name=rule.get("toolName", ""),
                        rule_content=rule.get("ruleContent", ""),
                    )
                    for rule in suggestion["rules"]
                ]
            updates.append(update)
        return PermissionResultAllow(
            updated_input=updated_input, updated_permissions=updates
        )
