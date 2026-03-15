"""
富文本消息解析器
处理飞书富文本消息类型，支持图片和文件资源下载
"""

from typing import Any, Dict, List, Optional

from app.biz.lark_message_parsers.base_parser import BaseMessageParser, cleaned_text
from app.biz.lark_message_parsers.file_parser import FileMessageParser
from app.biz.lark_message_parsers.image_parser import ImageMessageParser
from app.biz.lark_message_parsers.text_parser import TextMessageParser
from app.models.lark_models import (
    BlockTag,
    LarkFileMessage,
    LarkImageMessage,
    LarkMessage,
    LarkPostMessage,
    LarkTextMessage,
    ParsedMessage,
    Style,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


def format_text_with_style(text: str, styles: List[Style]) -> str:
    """
    根据样式添加文本格式

    Args:
        text: 原始文本
        style: 样式列表

    Returns:
        格式化后的文本
    """
    if not styles:
        return text
    formatted_text = text
    for s in styles:
        if s.bold:
            formatted_text = f"**{formatted_text}**"
        if s.italic:
            formatted_text = f"*{formatted_text}*"
        if s.underline:
            formatted_text = f"__{formatted_text}__"
        if s.strikethrough:
            formatted_text = f"~~{formatted_text}~~"

    return formatted_text


class RichTextMessageParser(BaseMessageParser):
    """富文本消息解析器"""

    def __init__(self):
        self.image_parser = ImageMessageParser()
        self.file_parser = FileMessageParser()
        self.text_parser = TextMessageParser()

    async def parse(self, message: LarkMessage) -> ParsedMessage:
        """
        解析富文本消息内容

        Args:
            content: 富文本内容，包含post结构
            **kwargs: 其他参数

        Returns:
            ParsedMessage: 解析后的消息对象
        """
        try:
            post_message = LarkPostMessage.model_validate_json(message.content_json_str)
            append_text = post_message.title + "\n" or ""

            for line in post_message.content:
                for block in line:
                    if block.tag == BlockTag.text.value:
                        parsed_result = await cleaned_text(block.text, message)
                        append_text += format_text_with_style(
                            parsed_result, block.style
                        )
                    elif block.tag == BlockTag.img.value:
                        lark_image_message = LarkImageMessage(image_key=block.image_key)
                        parsed_result = (
                            await self.image_parser.parse_lark_image_message(
                                lark_image_message, message
                            )
                        )
                        if parsed_result.parse_success:
                            append_text += parsed_result.render_text
                        else:
                            append_text += f"{lark_image_message.image_key} 图片解析失败: {parsed_result.error_message}"

                    elif block.tag == BlockTag.code_block.value:
                        append_text += f"```\n{block.language}"
                        append_text += block.text
                        append_text += f"```\n"

                    elif block.tag == BlockTag.hr.value:
                        append_text += "---"
                append_text += "\n"

            logger.info(
                "解析前的原始富文本内容:\n"
                + message.content_json_str
                + "\n解析后的文本内容:\n"
                + append_text
            )

            return ParsedMessage(
                parse_success=True, row_text="", render_text=append_text
            )

        except Exception as e:
            error_msg = f"富文本消息解析失败: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return ParsedMessage(parse_success=False, error_message=error_msg)
