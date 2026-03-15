"""
Memory 存储抽象层

实现 user/project 隔离的 Memory 存储
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.models.memory_models import MemoryEntry, MemoryType
from app.utils.logger import get_logger

logger = get_logger(__name__)


class NotesStorage:
    """Memory 存储抽象层"""

    # Memory 存储根目录
    MEMORY_ROOT = Path.home() / ".claude" / "memories"

    def __init__(self):
        self._ensure_directories()

    def _ensure_directories(self) -> None:
        """确保存储目录存在"""
        self.MEMORY_ROOT.mkdir(parents=True, exist_ok=True)
        (self.MEMORY_ROOT / "user").mkdir(exist_ok=True)
        (self.MEMORY_ROOT / "project").mkdir(exist_ok=True)

    def _encode_path(self, path: str) -> str:
        """编码路径为文件名（复用 SessionsService 的逻辑）"""
        if not path.startswith("/"):
            return path

        # 移除开头的 /
        path = path[1:]

        # Windows 路径检测
        if len(path) >= 2 and path[1] == ":" and path[0].isalpha():
            drive = path[0]
            rest = path[2:].replace("/", "-")
            return f"{drive}-{rest}"

        # Unix 路径：添加前缀 -
        return "-" + path.replace("/", "-")

    def _decode_path(self, encoded_path: str) -> str:
        """解码项目目录名称为实际路径（复用 SessionsService 的逻辑）"""
        if not encoded_path.startswith("-"):
            return encoded_path

        path = encoded_path.lstrip("-")

        # Windows 路径检测
        if len(path) >= 2 and path[1] == "-" and path[0].isalpha():
            drive = path[0]
            rest = path[2:].replace("-", "/")
            return f"{drive}:/{rest}"

        return "/" + path.replace("-", "/")

    def _get_user_memory_dir(self, user_id: str) -> Path:
        """获取用户记忆目录"""
        user_dir = self.MEMORY_ROOT / "user" / user_id
        user_dir.mkdir(parents=True, exist_ok=True)
        return user_dir

    def _get_project_memory_dir(self, project_path: str) -> Path:
        """获取项目记忆目录"""
        encoded = self._encode_path(project_path)
        project_dir = self.MEMORY_ROOT / "project" / encoded
        project_dir.mkdir(parents=True, exist_ok=True)
        return project_dir

    def _get_memory_file_path(
        self, user_id: str, memory_type: MemoryType, project_path: Optional[str] = None
    ) -> Path:
        """获取记忆文件路径"""
        if memory_type == MemoryType.USER:
            return self._get_user_memory_dir(user_id) / "memories.json"
        else:
            if not project_path:
                raise ValueError("项目记忆需要 project_path")
            return self._get_project_memory_dir(project_path) / "memories.json"

    async def save_memory(
        self,
        user_id: str,
        memory_type: MemoryType,
        memory: MemoryEntry,
        context: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """保存记忆"""
        try:
            # 更新时间戳
            memory.updated_at = datetime.now()
            if not memory.created_by:
                memory.created_by = user_id

            # 确定存储路径
            project_path = None
            if memory_type == MemoryType.PROJECT:
                project_path = context.get("cwd") if context else None
                if not project_path:
                    logger.warning("项目记忆缺少 cwd,使用用户记忆")
                    memory_type = MemoryType.USER

            file_path = self._get_memory_file_path(user_id, memory_type, project_path)

            # 读取现有记忆
            memories = self._load_memories_from_file(file_path)

            # 检查是否已存在
            existing_index = next(
                (i for i, m in enumerate(memories) if m.id == memory.id), None
            )
            if existing_index is not None:
                # 更新
                memory.created_at = memories[existing_index].created_at  # 保留创建时间
                memories[existing_index] = memory
            else:
                # 新增
                if memory.created_at == datetime.now():
                    # 避免多个记忆有相同的创建时间
                    pass
                memories.append(memory)

            # 保存
            self._save_memories_to_file(file_path, memories)

            logger.info(
                f"记忆已保存 - type: {memory_type}, "
                f"id: {memory.id}, user: {user_id}, "
                f"project: {project_path}"
            )
            return True

        except Exception as e:
            logger.error(f"保存记忆失败: {e}", exc_info=True)
            return False

    def _load_memories_from_file(self, file_path: Path) -> List[MemoryEntry]:
        """从文件加载记忆"""
        if not file_path.exists():
            return []

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            return [MemoryEntry(**item) for item in data]
        except Exception as e:
            logger.warning(f"加载记忆文件失败 {file_path}: {e}")
            return []

    def _save_memories_to_file(
        self, file_path: Path, memories: List[MemoryEntry]
    ) -> None:
        """保存记忆到文件"""
        data = [memory.model_dump_json() for memory in memories]
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    async def list_memories(
        self,
        user_id: str,
        memory_type: Optional[MemoryType] = None,
        project_path: Optional[str] = None,
        tags: Optional[List[str]] = None,
        limit: int = 50,
    ) -> List[MemoryEntry]:
        """列出记忆"""
        results = []

        if memory_type is None or memory_type == MemoryType.USER:
            # 加载用户记忆
            user_file = self._get_user_memory_dir(user_id) / "memories.json"
            user_memories = self._load_memories_from_file(user_file)
            # 设置 memory_type
            for memory in user_memories:
                memory.memory_type = MemoryType.USER
            results.extend(user_memories)

        if memory_type is None or memory_type == MemoryType.PROJECT:
            # 加载项目记忆
            if project_path:
                project_file = (
                    self._get_project_memory_dir(project_path) / "memories.json"
                )
                project_memories = self._load_memories_from_file(project_file)
                # 设置 memory_type
                for memory in project_memories:
                    memory.memory_type = MemoryType.PROJECT
                results.extend(project_memories)
            else:
                # 加载所有项目记忆
                project_root = self.MEMORY_ROOT / "project"
                if project_root.exists():
                    for project_dir in project_root.iterdir():
                        if project_dir.is_dir():
                            project_file = project_dir / "memories.json"
                            if project_file.exists():
                                project_memories = self._load_memories_from_file(
                                    project_file
                                )
                                # 设置 memory_type
                                for memory in project_memories:
                                    memory.memory_type = MemoryType.PROJECT
                                results.extend(project_memories)

        # 按标签过滤
        if tags:
            results = [m for m in results if any(tag in m.tags for tag in tags)]

        # 按更新时间排序
        results.sort(key=lambda m: m.updated_at, reverse=True)

        # 更新访问统计
        for memory in results[:limit]:
            memory.access_count += 1
            memory.last_accessed_at = datetime.now()

        return results[:limit]

    async def get_memory(self, user_id: str, memory_id: str) -> Optional[MemoryEntry]:
        """获取单个记忆"""
        # 搜索用户记忆
        user_file = self._get_user_memory_dir(user_id) / "memories.json"
        memories = self._load_memories_from_file(user_file)
        result = next((m for m in memories if m.id == memory_id), None)
        if result:
            result.memory_type = MemoryType.USER
            # 更新访问统计
            result.access_count += 1
            result.last_accessed_at = datetime.now()
            return result

        # 搜索项目记忆
        project_root = self.MEMORY_ROOT / "project"
        if project_root.exists():
            for project_dir in project_root.iterdir():
                if project_dir.is_dir():
                    project_file = project_dir / "memories.json"
                    if project_file.exists():
                        memories = self._load_memories_from_file(project_file)
                        result = next((m for m in memories if m.id == memory_id), None)
                        if result:
                            result.memory_type = MemoryType.PROJECT
                            # 更新访问统计
                            result.access_count += 1
                            result.last_accessed_at = datetime.now()
                            return result

        return None

    async def delete_memory(self, user_id: str, memory_id: str) -> bool:
        """删除记忆"""
        # 搜索并删除用户记忆
        user_file = self._get_user_memory_dir(user_id) / "memories.json"
        memories = self._load_memories_from_file(user_file)

        if any(m.id == memory_id for m in memories):
            memories = [m for m in memories if m.id != memory_id]
            self._save_memories_to_file(user_file, memories)
            logger.info(f"已删除用户记忆 - id: {memory_id}, user: {user_id}")
            return True

        # 搜索并删除项目记忆
        project_root = self.MEMORY_ROOT / "project"
        if project_root.exists():
            for project_dir in project_root.iterdir():
                if project_dir.is_dir():
                    project_file = project_dir / "memories.json"
                    if project_file.exists():
                        memories = self._load_memories_from_file(project_file)
                        if any(m.id == memory_id for m in memories):
                            memories = [m for m in memories if m.id != memory_id]
                            self._save_memories_to_file(project_file, memories)
                            logger.info(f"已删除项目记忆 - id: {memory_id}")
                            return True

        logger.warning(f"未找到要删除的记忆 - id: {memory_id}, user: {user_id}")
        return False

    async def update_memory(
        self, user_id: str, memory_id: str, update_request: "MemoryUpdateRequest"
    ) -> Optional[MemoryEntry]:
        """更新记忆"""
        from app.models.memory_models import MemoryUpdateRequest

        # 搜索并更新用户记忆
        user_file = self._get_user_memory_dir(user_id) / "memories.json"
        memories = self._load_memories_from_file(user_file)

        for i, memory in enumerate(memories):
            if memory.id == memory_id:
                # 应用更新
                if update_request.title is not None:
                    memory.title = update_request.title
                if update_request.content is not None:
                    memory.content = update_request.content
                if update_request.tags is not None:
                    memory.tags = update_request.tags
                if update_request.importance is not None:
                    memory.importance = update_request.importance

                memory.updated_at = datetime.now()
                memories[i] = memory

                self._save_memories_to_file(user_file, memories)
                logger.info(f"已更新用户记忆 - id: {memory_id}")
                return memory

        # 搜索并更新项目记忆
        project_root = self.MEMORY_ROOT / "project"
        if project_root.exists():
            for project_dir in project_root.iterdir():
                if project_dir.is_dir():
                    project_file = project_dir / "memories.json"
                    if project_file.exists():
                        memories = self._load_memories_from_file(project_file)
                        for i, memory in enumerate(memories):
                            if memory.id == memory_id:
                                # 应用更新
                                if update_request.title is not None:
                                    memory.title = update_request.title
                                if update_request.content is not None:
                                    memory.content = update_request.content
                                if update_request.tags is not None:
                                    memory.tags = update_request.tags
                                if update_request.importance is not None:
                                    memory.importance = update_request.importance

                                memory.updated_at = datetime.now()
                                memories[i] = memory

                                self._save_memories_to_file(project_file, memories)
                                logger.info(f"已更新项目记忆 - id: {memory_id}")
                                return memory

        logger.warning(f"未找到要更新的记忆 - id: {memory_id}, user: {user_id}")
        return None


# 全局实例
memory_storage = NotesStorage()
