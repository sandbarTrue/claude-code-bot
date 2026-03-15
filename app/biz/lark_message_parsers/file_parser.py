"""
文件消息解析器
处理飞书文件消息类型
"""

from app.biz.lark_message_parsers.base_parser import BaseMessageParser
from app.client.agent_client_facade import agent_client
from app.client.lark_http_api import download_resource
from app.models.lark_models import (
    LarkFileMessage,
    LarkMessage,
    ParsedMessage,
    ResourceType,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


class FileMessageParser(BaseMessageParser):
    """文件消息解析器"""

    def __init__(self):
        pass

    async def parse_lark_file_message(
        self, file_message: LarkFileMessage, message: LarkMessage
    ) -> ParsedMessage:
        try:
            file_data, actual_file_name = await download_resource(
                message.message_id, ResourceType.file, file_message.file_key
            )
            if file_data:
                actual_file_name = (
                    file_message.file_name or actual_file_name or file_message.file_key
                )

                file_path = await agent_client.save_resource(
                    message.chat_id, actual_file_name, ResourceType.file, file_data
                )

                logger.debug(
                    f"文件消息解析成功 - file_key: {file_message.file_key}, 大小: {len(file_data)} bytes"
                )

                return ParsedMessage(
                    parse_success=True,
                    row_text=file_message.file_key,
                    render_text=f"<--[文件: {file_path}] --/>",
                )
            else:
                error_msg = f"文件下载失败 - file_key: {file_message.file_key}"
                logger.error(error_msg)
        except Exception as e:
            error_msg = f"文件消息解析失败: {str(e)}"
            logger.error(error_msg, exc_info=True)
        return ParsedMessage(
            parse_success=False,
            error_message=error_msg,
        )

    async def parse(self, message: LarkMessage) -> ParsedMessage:
        """
        解析文件消息内容

        Args:
            content: 文件内容，包含file_key和file_name
            **kwargs: 其他参数

        Returns:
            ParsedMessage: 解析后的消息对象
        """
        file_message = LarkFileMessage.model_validate_json(message.content_json_str)
        return await self.parse_lark_file_message(file_message, message)
