"""
图片消息解析器
处理飞书图片消息类型
"""

from typing import Any, Dict, Optional

from app.biz.lark_message_parsers.base_parser import BaseMessageParser
from app.client.agent_client_facade import agent_client
from app.client.lark_http_api import download_resource
from app.models.lark_models import (
    LarkImageMessage,
    LarkMessage,
    LarkResource,
    ParsedMessage,
    ParseMetaData,
    ResourceType,
)
from app.utils.file_storage import FileStorageHelper
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ImageMessageParser(BaseMessageParser):
    """图片消息解析器"""

    def __init__(self):
        pass

    async def parse_lark_image_message(
        self, image_message: LarkImageMessage, message: LarkMessage
    ) -> ParsedMessage:
        try:
            # 下载图片，获取真实文件名
            image_data, actual_image_name = await download_resource(
                message.message_id, ResourceType.image, image_message.image_key
            )

            if image_data:
                actual_file_name = actual_image_name or image_message.image_key

                file_path = await agent_client.save_resource(
                    message.chat_id, actual_file_name, ResourceType.image, image_data
                )

                logger.info(
                    f"图片消息解析成功 - image_key: {image_message.image_key}, 大小: {len(image_data)} bytes"
                )

                return ParsedMessage(
                    parse_success=True,
                    row_text=image_message.image_key,
                    render_text=f"<--[图片内容保存路径: {file_path}] --/>",
                )
            else:
                error_msg = f"图片下载失败 - image_key: {image_message.image_key}"
                logger.error(error_msg)

        except Exception as e:
            error_msg = f"图片消息解析失败: {str(e)}"
            logger.error(error_msg, exc_info=True)
        return ParsedMessage(parse_success=False, error_message=error_msg)

    async def parse(self, message: LarkMessage) -> ParsedMessage:
        """
        解析图片消息内容
        """
        image_message = LarkImageMessage.model_validate_json(message.content_json_str)
        return await self.parse_lark_image_message(image_message, message)
