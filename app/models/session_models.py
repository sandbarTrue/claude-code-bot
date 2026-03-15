"""会话相关的数据模型"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ClaudeSessionInfo(BaseModel):
    """Claude Code 会话基本信息"""

    session_id: str = Field(..., description="会话唯一标识（文件名）")
    title: Optional[str] = Field(
        None, description="会话标题（从 summary 提取，可能为空）"
    )
    first_user_message: str = Field(..., description="第一条用户消息（截取前50字符）")
    last_user_message: str = Field(..., description="最后一条用户消息（截取前50字符）")
    project_path: str = Field(..., description="项目目录路径（解析后）")
    cwd: str = Field(..., description="工作目录")
    file_path: str = Field(..., description="会话文件完整路径")
    modified_at: datetime = Field(..., description="文件修改时间")
    file_size: int = Field(..., description="文件大小（字节）")


class SessionDetailInfo(BaseModel):
    """会话详细信息"""

    session_id: str = Field(..., description="会话唯一标识")
    title: Optional[str] = Field(None, description="会话标题（从 summary 提取）")
    project_path: str = Field(..., description="项目目录路径")
    file_path: str = Field(..., description="会话文件完整路径")
    modified_at: datetime = Field(..., description="文件修改时间")
    file_size: int = Field(..., description="文件大小（字节）")
    message_count: int = Field(..., description="消息总数")
    message_types: dict[str, int] = Field(
        default_factory=dict, description="各类型消息数量"
    )


class RecentMessage(BaseModel):
    """会话历史消息"""

    role: str = Field(..., description="消息角色：用户 或 AI")
    content: str = Field(..., description="消息内容（已截断）")
    timestamp: Optional[str] = Field(None, description="消息时间戳")
