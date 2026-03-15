from abc import ABC, abstractmethod
from typing import Any, Dict

from app.client.bot_info_provider import bot_info_provider
from app.models.lark_models import LarkMessage, ParsedMessage, UserType


class BaseMessageParser(ABC):
    """消息内容解析器基类"""

    @abstractmethod
    async def parse(self, message: LarkMessage) -> ParsedMessage:
        """解析消息内容"""
        pass


async def cleaned_text(raw_text: str, lark_message: LarkMessage) -> str:
    bot_info = None
    for mention in lark_message.mentions:
        user_text = f"「@用户: {mention.name}」"
        if mention.user_type == UserType.bot:
            if bot_info is None:
                bot_info = await bot_info_provider.get_bot_info()
            if bot_info and bot_info.open_id == mention.open_id:
                user_text = "@你"
        raw_text = raw_text.replace(mention.key, user_text)
    return raw_text


async def is_at_bot(lark_message: LarkMessage) -> bool:
    bot_info = await bot_info_provider.get_bot_info()
    if not bot_info:
        return False
    for mention in lark_message.mentions:
        if bot_info.open_id == mention.open_id:
            return True
    return False
