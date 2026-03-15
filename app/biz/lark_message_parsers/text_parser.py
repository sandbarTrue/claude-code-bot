"""
文本消息解析器
处理飞书文本消息类型
"""

import re

from app.biz.lark_message_parsers.base_parser import BaseMessageParser, cleaned_text
from app.models.lark_models import LarkMessage, LarkTextMessage, ParsedMessage
from app.utils.logger import get_logger

logger = get_logger(__name__)


class TextMessageParser(BaseMessageParser):
    """文本消息解析器"""

    def __init__(self, document_processor=None):
        """
        初始化文本消息解析器

        Args:
            document_processor: 文档处理器实例（可选）
        """
        self.document_processor = document_processor

    async def parse(self, message: LarkMessage) -> ParsedMessage:
        """
        解析文本消息内容

        Args:
            content: 消息内容字典，格式: {"text": "消息文本"}
            **kwargs: 其他参数

        Returns:
            ParsedMessage: 解析后的消息对象
        """
        try:
            # 提取文本内容
            text_message = LarkTextMessage.model_validate_json(message.content_json_str)
            text = await cleaned_text(text_message.text, message)
            logger.info(
                f"原始文本长度: {len(text_message.text)}, 清理后文本长度: {len(text)}, @用户数: {len(message.mentions)}"
            )
            return ParsedMessage(
                parse_success=True, row_text=text_message.text, render_text=text
            )

        except Exception as e:
            error_msg = f"文本消息解析失败: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return ParsedMessage(parse_success=False, error_message=error_msg)
