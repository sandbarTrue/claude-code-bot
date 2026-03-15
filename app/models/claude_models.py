from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ResponseType(Enum):
    text = "text"
    tool_use = "tool_use"


class SemanticMessageType(str, Enum):
    """语义化消息类型枚举"""

    THINKING = "thinking"
    TEXT_RESPONSE = "text_response"
    TOOL_USE = "tool_use"
    TOOL_RESULT = "tool_result"
    ERROR = "error"
    COMPLETION = "completion"


class ToolRequest(BaseModel):
    """工具使用请求模型"""

    tool_name: str = Field(..., description="工具名称")
    tool_input: Dict[str, Any] = Field(..., description="工具输入参数")
    tool_use_id: str = Field(..., description="工具调用用ID")
    user_id: str = Field(..., description="用户ID")
    chat_id: str = Field(..., description="会话ID")
    timestamp: datetime = Field(default_factory=datetime.now, description="请求时间")
    status: str = Field(default="pending", description="请求状态")


class ClaudeResponse(BaseModel):
    """Claude Code Agent响应模型"""

    response_type: ResponseType = Field(..., description="响应类型")
    markdown: bool = Field(default=False, description="是否使用markdown 渲染")
    content: str = Field(default="", description="响应内容")
    tool_requests: Optional[List[ToolRequest]] = Field(
        default_factory=list, description="工具使用请求"
    )
    timestamp: datetime = Field(default_factory=datetime.now, description="响应时间")
    chat_id: str = Field(..., description="会话ID")
