import contextvars
from typing import Dict, Optional, Tuple

from app.utils.logger import get_logger

logger = get_logger(__name__)

# 线程级别的上下文变量
_user_id_context = contextvars.ContextVar[Optional[str]]("user_id", default=None)
_chat_id_context = contextvars.ContextVar[Optional[str]]("chat_id", default=None)


class ContextVariable:

    def __init__(self):
        # 内存中的用户chat_id映射（生产环境应该使用Redis等持久化存储）
        self._user_chat_map: Dict[str, str] = {}

    def set(self, user_id: str, chat_id: Optional[str] = None) -> Optional[str]:
        """设置线程级别的用户会话信息"""
        try:
            # 设置线程上下文变量
            _user_id_context.set(user_id)
            _chat_id_context.set(chat_id)

            # 同时维护内存映射（保持向后兼容性）
            if user_id and chat_id:
                self._user_chat_map[user_id] = chat_id

            return chat_id

        except Exception as e:
            logger.error(f"设置线程上下文失败: {e}", exc_info=True)
            return None

    def get_chat_id(self) -> Optional[str]:
        """获取当前线程上下文中的chat_id（无需参数）"""
        chat_id = _chat_id_context.get()
        if not chat_id:
            logger.warning("当前线程上下文中没有chat_id")
            return None  # 不再返回任意chat_id，避免混用
        return chat_id

    def get_user_id(self) -> Optional[str]:
        """获取当前线程上下文中的user_id"""
        user_id = _user_id_context.get()
        if not user_id:
            logger.warning("当前线程上下文中没有user_id")
            return None  # 不再返回任意user_id，避免混用
        return user_id

    def get_chat_id_with_user(self, user_id: str) -> Optional[str]:
        """获取指定用户的私聊chat_id（保持向后兼容性）"""
        return self._user_chat_map.get(user_id)


context_variable = ContextVariable()
