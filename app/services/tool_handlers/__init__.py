"""
工具处理器服务模块

提供 Claude Code Agent 工具的统一处理机制，
使用策略模式实现可扩展的工具处理架构。
"""

from typing import Any, Dict

from claude_agent_sdk import HookContext

from .ask_user_question_handler import AskUserQuestionToolHandler
from .base import PermissionHandlerBase, ToolHandlerBase
from .bash_handler import BashToolHandler
from .exit_plan_handler import ExitPlanModeToolHandler
from .factory import PermissionHandlerFactory, ToolHandlerFactory
from .permission_handlers import (
    AskUserQuestionPermissionHandler,
    DefaultPermissionHandler,
    ExitPlanPermissionHandler,
)


# 导出处理器函数供外部使用
async def handle_bash(
    input_data: Dict[str, Any], tool_use_id: str, context: HookContext
) -> Dict[str, Any]:
    """处理 Bash 工具请求"""
    handler = BashToolHandler(tool_use_id, context)
    return await handler.handle(input_data)


async def handle_exit_plan_mode(
    input_data: Dict[str, Any], tool_use_id: str, context: HookContext
) -> Dict[str, Any]:
    """处理 ExitPlanMode 工具请求"""
    handler = ExitPlanModeToolHandler(tool_use_id, context)
    return await handler.handle(input_data)


async def handle_ask_user_question(
    input_data: Dict[str, Any], tool_use_id: str, context: HookContext
) -> Dict[str, Any]:
    """处理 AskUserQuestion 工具请求"""
    handler = AskUserQuestionToolHandler(tool_use_id, context)
    return await handler.handle(input_data)


__all__ = [
    # 基础类
    "ToolHandlerBase",
    "PermissionHandlerBase",
    # 工具处理器
    "BashToolHandler",
    "ExitPlanModeToolHandler",
    "AskUserQuestionToolHandler",
    # 权限处理器
    "ExitPlanPermissionHandler",
    "AskUserQuestionPermissionHandler",
    "DefaultPermissionHandler",
    # 工厂类
    "ToolHandlerFactory",
    "PermissionHandlerFactory",
]
