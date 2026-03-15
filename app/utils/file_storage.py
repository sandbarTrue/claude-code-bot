"""
文件存储服务 - 管理Feishu文件在本地暂存区的存储
"""

import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import aiofiles
import aiofiles.os

from app.models.lark_models import ResourceType
from app.utils.logger import get_logger

logger = get_logger(__name__)


class FileStorageHelper:
    """管理Feishu文件在本地暂存区的存储服务"""

    def __init__(self, base_path: str):
        """
        初始化文件存储服务

        Args:
            base_path: 基础路径（通常是Claude Client的CWD）
        """
        self.base_path = Path(base_path)
        self.TEMP_DIR = self.base_path / ".feishu_temp"
        self.IMAGES_DIR = self.TEMP_DIR / ResourceType.image.value
        self.FILES_DIR = self.TEMP_DIR / ResourceType.file.value
        self.INDEX_FILE = self.TEMP_DIR / "index.json"
        self._index: Dict[str, Any] = {}

    async def initialize(self) -> bool:
        """
        初始化暂存区目录结构

        Returns:
            是否成功初始化
        """
        try:
            # 创建目录结构
            await aiofiles.os.makedirs(str(self.IMAGES_DIR), exist_ok=True)
            await aiofiles.os.makedirs(str(self.FILES_DIR), exist_ok=True)
            # 确保gitignore配置
            await self._ensure_gitignore()

            logger.info(f"文件暂存区已初始化: {self.TEMP_DIR}")
            return True

        except Exception as e:
            logger.error(f"初始化文件暂存区失败: {e}")
            return False

    def _generate_safe_filename(self, original_filename: Optional[str]) -> str:
        """
        生成安全的文件名（包含4位UUID）

        Args:
            original_filename: 原始文件名
            file_key: 文件key
            prefix: 前缀（如时间戳）

        Returns:
            安全的文件名
        """
        timestamp = datetime.now().strftime("%H%M%S")
        short_uuid = str(uuid.uuid4())[:2]  # 4位UUID

        if original_filename:
            # 清理文件名，移除路径和特殊字符
            clean_name = Path(original_filename).name
            clean_name = "".join(c for c in clean_name if c.isalnum() or c in "._-")
            if not clean_name or clean_name.startswith("."):
                clean_name = f"file_{clean_name}"

            safe_filename = f"{timestamp}_{short_uuid}_{clean_name}"
        else:
            safe_filename = f"{timestamp}_{short_uuid}"

        return safe_filename

    async def save_image(
        self, image_data: bytes, image_key: str, filename: Optional[str] = None
    ) -> Optional[str]:
        """
        保存图片到暂存区

        Args:
            image_data: 图片二进制数据
            image_key: 飞书图片key
            filename: 原始文件名（可选）

        Returns:
            保存的相对路径，失败返回None
        """
        try:
            # 生成安全的文件名（包含4位UUID）
            safe_filename = self._generate_safe_filename(filename, image_key)

            # 保存文件
            file_path = self.IMAGES_DIR / safe_filename
            async with aiofiles.open(str(file_path), "wb") as f:
                await f.write(image_data)

            # 更新索引
            relative_path = f".feishu_temp/images/{safe_filename}"
            timestamp = datetime.now().strftime("%H%M%S")
            self._index[image_key] = {
                "type": "image",
                "path": relative_path,
                "filename": filename or safe_filename,
                "timestamp": timestamp,
                "size": len(image_data),
                "uuid": "",
            }
            await self._save_index()

            logger.info(
                f"图片已保存: {relative_path} (文件名: {filename or safe_filename})"
            )
            return relative_path

        except Exception as e:
            logger.error(f"保存图片失败: {e}")
            return None

    async def save_resource(
        self, file_data: bytes, filename: str, resource_type: ResourceType
    ) -> Optional[str]:
        """
        保存文件到暂存区
        """
        try:
            # 生成安全的文件名（包含4位UUID）
            safe_filename = self._generate_safe_filename(filename)

            # 保存文件
            file_path = self.TEMP_DIR / resource_type.value / safe_filename
            async with aiofiles.open(str(file_path), "wb") as f:
                await f.write(file_data)
            logger.info(f"文件已保存: {file_path} (文件名: {filename})")
            return file_path

        except Exception as e:
            logger.error(f"保存文件失败: {e}")
            return None

    async def _ensure_gitignore(self) -> bool:
        """
        确保 .gitignore 包含暂存区忽略规则

        Returns:
            是否需要添加新的忽略规则
        """
        try:
            gitignore_path = self.base_path / ".gitignore"
            ignore_pattern = ".feishu_temp/"

            # 检查是否有git
            git_path = self.base_path / ".git"
            if not await aiofiles.os.path.exists(str(git_path)):
                return False

            # 读取现有gitignore
            existing_patterns = []
            if await aiofiles.os.path.exists(str(gitignore_path)):
                async with aiofiles.open(
                    str(gitignore_path), "r", encoding="utf-8"
                ) as f:
                    content = await f.read()
                    existing_patterns = content.strip().split("\n")

            # 检查是否已存在
            if ignore_pattern in existing_patterns:
                return False

            # 添加新规则
            async with aiofiles.open(str(gitignore_path), "a", encoding="utf-8") as f:
                await f.write(f"\n# Feishu Bot 暂存区\n{ignore_pattern}\n")

            logger.info("已更新 .gitignore 忽略暂存区")
            return True

        except Exception as e:
            logger.error(f"更新 .gitignore 失败: {e}")
            return False

    async def cleanup_all(self) -> bool:
        """
        清理整个暂存区

        Returns:
            是否成功清理
        """
        try:
            if await aiofiles.os.path.exists(str(self.TEMP_DIR)):
                shutil.rmtree(str(self.TEMP_DIR))
                logger.info("文件暂存区已清理")
            return True
        except Exception as e:
            logger.error(f"清理暂存区失败: {e}")
            return False
