"""Memory 相关的数据模型

使用 Pydantic BaseModel 定义所有记忆相关的数据结构
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class MemoryType(str, Enum):
    """Memory 类型枚举"""

    USER = "user"  # 用户级记忆
    PROJECT = "project"  # 项目级记忆


class MemoryCategory(str, Enum):
    """Memory 分类枚举"""

    PROJECT_CONVENTION = "project_convention"  # 项目约定
    IMPORTANT_CONCLUSION = "important_conclusion"  # 重要结论
    USER_PREFERENCE = "user_preference"  # 用户偏好
    CONTEXT_INFO = "context_info"  # 上下文信息


class MemoryImportance(str, Enum):
    """Memory 重要程度"""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class MemoryContent(BaseModel):
    category: MemoryCategory = Field(..., description="记忆分类")
    title: str = Field(..., min_length=1, max_length=100, description="记忆标题")
    content: str = Field(..., min_length=1, max_length=5000, description="记忆内容")
    # 元数据
    tags: List[str] = Field(default_factory=list, description="标签列表")
    importance: MemoryImportance = Field(
        default=MemoryImportance.MEDIUM, description="重要程度"
    )


class MemoryList(BaseModel):
    memories: List[MemoryContent]


class MemoryEntry(MemoryContent):
    """Memory 条目模型"""

    # 基础字段
    id: str = Field(default_factory=lambda: uuid4().hex, description="记忆唯一ID")
    memory_type: MemoryType = Field(..., description="记忆类型 (user/project)")

    # 关联信息
    session_id: Optional[str] = Field(None, description="关联的会话ID")
    project_path: Optional[str] = Field(None, description="关联的项目路径")

    # 时间戳
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")
    created_by: str = Field(..., description="创建者用户ID")

    # 访问统计
    access_count: int = Field(default=0, description="访问次数")
    last_accessed_at: Optional[datetime] = Field(None, description="最后访问时间")


class MemoryUpdateRequest(BaseModel):
    """Memory 更新请求模型"""

    title: Optional[str] = Field(None, min_length=1, max_length=100)
    content: Optional[str] = Field(None, min_length=1, max_length=5000)
    tags: Optional[List[str]] = None
    importance: Optional[MemoryImportance] = None


class MemoryExtractionContext(BaseModel):
    """记忆提取上下文"""

    session_id: str
    transcript_path: str
    cwd: str
    user_id: str
    chat_id: str
    messages: List[Dict[str, Any]] = Field(default_factory=list)


class MemoryConfirmation(BaseModel):
    """Memory 确认请求"""

    confirmation_id: str
    session_id: str
    user_id: str
    chat_id: str
    cwd: str
    candidate_memories: List[MemoryEntry]
    created_at: datetime
    expires_at: Optional[datetime] = None
