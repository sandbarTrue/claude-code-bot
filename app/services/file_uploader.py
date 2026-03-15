from __future__ import annotations

from pathlib import Path

import lark_oapi as lark
from lark_oapi.api.im.v1 import (
    CreateFileRequest,
    CreateFileRequestBody,
    CreateMessageRequestBody,
    CreateMessageRequest,
)

from app.client.lark_http_api import lark_http_client
from app.utils.logger import get_logger

logger = get_logger(__name__)


class FileUploader:
    """File upload service."""

    async def upload_and_send_file(
        self,
        chat_id: str,
        file_path: str,
        filename: str,
    ) -> bool:
        """Upload a file and send it to the user."""
        try:
            file = Path(file_path)
            if not file.exists():
                logger.error(f"File not found: {file_path}")
                return False

            file_size = file.stat().st_size
            max_size = 100 * 1024 * 1024  # Feishu limit: 100MB
            if file_size > max_size:
                logger.error(f"File too large: {file_size} bytes > {max_size} bytes")
                return False

            file_type = self._infer_file_type(filename)

            # 1. Upload file to Feishu
            with file.open("rb") as file_handle:
                request_body = (
                    CreateFileRequestBody.builder()
                    .file_type(file_type)
                    .file_name(filename)
                    .file(file_handle)
                    .build()
                )

                request = CreateFileRequest.builder().request_body(request_body).build()
                response = lark_http_client.im.v1.file.create(request)

            if not response.success():
                logger.error(f"File upload failed: {response.msg}, code: {response.code}")
                return False

            file_key = response.data.file_key
            logger.info(f"File uploaded: {filename}, file_key: {file_key}")

            # 2. Send file message
            message_content = {"file_key": file_key}

            msg_body = (
                CreateMessageRequestBody.builder()
                .receive_id(chat_id)
                .msg_type("file")
                .content(lark.JSON.marshal(message_content))
                .build()
            )

            msg_request = (
                CreateMessageRequest.builder()
                .request_body(msg_body)
                .receive_id_type("chat_id")
                .build()
            )

            msg_response = lark_http_client.im.v1.message.create(msg_request)

            if msg_response.success():
                logger.info(f"File sent: {filename}, chat_id: {chat_id}")
                return True

            logger.error(f"File send failed: {msg_response.msg}, code: {msg_response.code}")
            return False

        except Exception as e:
            logger.error(f"File upload failed: {e}", exc_info=True)
            return False

    def _infer_file_type(self, filename: str) -> str:
        ext = Path(filename).suffix.lower()
        doc_exts = {
            ".doc",
            ".docx",
            ".pdf",
            ".xls",
            ".xlsx",
            ".ppt",
            ".pptx",
        }
        return "doc" if ext in doc_exts else "stream"


file_uploader = FileUploader()
