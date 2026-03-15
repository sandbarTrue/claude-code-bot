"""
工具处理器工厂类
"""

from typing import Optional, Type

from claude_agent_sdk import HookContext, ToolPermissionContext

from .base import PermissionHandlerBase, ToolHandlerBase
from .permission_handlers import (
    AskUserQuestionPermissionHandler,
    DefaultPermissionHandler,
    ExitPlanPermissionHandler,
)


class ToolHandlerFactory:
    """工具处理器工厂类"""

    _handlers = {}

    @classmethod
    def register_handler(cls, tool_name: str, handler_class: Type[ToolHandlerBase]):
        """注册工具处理器"""
        cls._handlers[tool_name] = handler_class

    @classmethod
    def create_handler(
        cls, tool_name: str, tool_use_id: str, context: HookContext
    ) -> Optional[ToolHandlerBase]:
        """创建工具处理器实例"""
        handler_class = cls._handlers.get(tool_name)
        if handler_class:
            return handler_class(tool_use_id, context)
        return None

    @classmethod
    def get_registered_tools(cls):
        """获取已注册的工具列表"""
        return list(cls._handlers.keys())


class PermissionHandlerFactory:
    """权限处理器工厂类"""

    _handlers = {}
    _default_handler = DefaultPermissionHandler

    @classmethod
    def register_handler(
        cls, tool_name: str, handler_class: Type[PermissionHandlerBase]
    ):
        """注册权限处理器"""
        cls._handlers[tool_name] = handler_class

    @classmethod
    def create_handler(cls, tool_name: str) -> PermissionHandlerBase:
        """创建权限处理器实例"""
        handler_class = cls._handlers.get(tool_name, cls._default_handler)
        return handler_class()

    @classmethod
    def set_default_handler(cls, handler_class: Type[PermissionHandlerBase]):
        """设置默认处理器"""
        cls._default_handler = handler_class


# 注册默认的权限处理器
PermissionHandlerFactory.register_handler("ExitPlanMode", ExitPlanPermissionHandler)
PermissionHandlerFactory.register_handler(
    "AskUserQuestion", AskUserQuestionPermissionHandler
)
