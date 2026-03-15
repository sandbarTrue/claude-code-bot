"""Mock飞书消息工具

用于创建测试用的飞书消息对象,绕过飞书WebSocket依赖,快速测试功能。
"""

import json
import uuid
from typing import List, Optional

from app.models.lark_models import (
    ChatType,
    LarkMessage,
    MessageMention,
    MessageType,
)


def create_mock_lark_message(
    text: str,
    user_id: str,
    chat_id: str,
    message_type: MessageType = MessageType.TEXT,
    chat_type: ChatType = ChatType.P2P,
    mentions: Optional[List[MessageMention]] = None,
) -> LarkMessage:
    """创建Mock飞书消息对象

    快速构造测试用的LarkMessage对象,无需连接飞书WebSocket。

    Args:
        text: 消息文本内容
        user_id: 用户ID（必须在白名单中）
        chat_id: 会话ID
        message_type: 消息类型,默认为文本消息
        chat_type: 会话类型,默认为P2P私聊
        mentions: 提及的用户列表（用于@消息）

    Returns:
        LarkMessage: 完整的飞书消息模型

    Examples:
        >>> # 创建简单文本消息
        >>> msg = create_mock_lark_message(
        ...     text="你好",
        ...     user_id="ou_test_user",
        ...     chat_id="oc_test_chat"
        ... )

        >>> # 创建带@的消息
        >>> from app.models.lark_models import MessageMention, UserType
        >>> mentions = [
        ...     MessageMention(
        ...         user_type=UserType.user,
        ...         key="@test",
        ...         name="测试用户",
        ...         open_id="ou_test"
        ...     )
        ... ]
        >>> msg = create_mock_lark_message(
        ...     text="@test 你好",
        ...     user_id="ou_sender",
        ...     chat_id="oc_chat",
        ...     mentions=mentions
        ... )
    """
    # 构建消息内容（文本消息格式）
    content = {"text": text}
    content_json_str = json.dumps(content, ensure_ascii=False)

    # 创建LarkMessage对象
    return LarkMessage(
        message_id=f"om_test_{uuid.uuid4().hex[:16]}",
        chat_id=chat_id,
        user_id=user_id,
        message_type=message_type,
        content_json_str=content_json_str,
        chat_type=chat_type,
        mentions=mentions or [],
    )
