from __future__ import annotations

import time
import uuid
from enum import Enum
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class ToolDisplayMode(str, Enum):
    full = "full"
    simplified = "simplified"
    silent = "silent"


class ToolDisplayHint(BaseModel):
    mode: ToolDisplayMode = ToolDisplayMode.full
    max_length: Optional[int] = None
    show_input: bool = True
    show_output: bool = True


class AgentCapabilities(BaseModel):
    supports_resume: bool = False
    supports_fork_session: bool = False
    supports_permission_mode: bool = False
    supports_slash_commands: bool = False


class AgentAttachment(BaseModel):
    type: Literal["file", "image", "text", "lark_doc_md"]
    name: Optional[str] = None
    bytes_content: Optional[bytes] = None
    path: Optional[str] = None
    mime_type: Optional[str] = None
    extra: dict[str, Any] = Field(default_factory=dict)


class AgentQueryRequest(BaseModel):
    chat_id: str
    user_id: Optional[str] = None
    input_text: str
    attachments: list[AgentAttachment] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    # Model selection for this specific request (overrides global default)
    # Supported values: "opus", "sonnet", "haiku" (short aliases)
    # Or full model names: "claude-opus-4-1-20250805", "claude-sonnet-4-5", etc.
    model: Optional[str] = None
    fallback_model: Optional[str] = None


class AgentStreamEvent(BaseModel):
    chat_id: str
    session_id: Optional[str] = None
    event_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    ts_ms: int = Field(default_factory=lambda: int(time.time() * 1000))
    kind: Literal[
        "text",
        "thinking",
        "tool_call",
        "tool_result",
        "session_init",
        "metrics",
        "error",
    ]


class AgentTextEvent(AgentStreamEvent):
    kind: Literal["text"] = "text"
    text: str
    markdown: bool = True


class AgentThinkingEvent(AgentStreamEvent):
    kind: Literal["thinking"] = "thinking"
    thinking: str


class AgentToolCallEvent(AgentStreamEvent):
    kind: Literal["tool_call"] = "tool_call"
    tool_call_id: str
    tool_name: str
    tool_input: dict[str, Any] = Field(default_factory=dict)
    display_hint: ToolDisplayHint = Field(default_factory=ToolDisplayHint)


class AgentToolResultEvent(AgentStreamEvent):
    kind: Literal["tool_result"] = "tool_result"
    tool_call_id: str
    tool_name: Optional[str] = None
    content: Any = None
    is_error: bool = False
    display_hint: ToolDisplayHint = Field(default_factory=ToolDisplayHint)


class AgentSessionInitEvent(AgentStreamEvent):
    kind: Literal["session_init"] = "session_init"
    session_id: str
    cwd: Optional[str] = None
    add_dirs: list[str] = Field(default_factory=list)
    capabilities: AgentCapabilities = Field(default_factory=AgentCapabilities)
    discovered_slash_commands: list[str] = Field(default_factory=list)


class AgentResultMetricsEvent(AgentStreamEvent):
    kind: Literal["metrics"] = "metrics"
    duration_ms: Optional[int] = None
    total_tokens: Optional[int] = None
    raw_usage: Optional[dict[str, Any]] = None


class AgentErrorEvent(AgentStreamEvent):
    kind: Literal["error"] = "error"
    message: str
    exception_type: Optional[str] = None
    retryable: bool = False


class AgentQueryResponse(BaseModel):
    chat_id: str
    session_id: Optional[str] = None
    final_text: Optional[str] = None
    metrics: Optional[AgentResultMetricsEvent] = None
    events: list[AgentStreamEvent] = Field(default_factory=list)


class SessionCreateMode(str, Enum):
    new = "new"
    resume = "resume"


class SessionCreateSpec(BaseModel):
    mode: SessionCreateMode = SessionCreateMode.new
    resume_session_id: Optional[str] = None
    fork_session: bool = False
    cwd: Optional[str] = None
    add_dirs: list[str] = Field(default_factory=list)
    permission_mode: Optional[str] = None
    # Model selection for this session
    model: Optional[str] = None
    fallback_model: Optional[str] = None


class WorkspaceDirsDelta(BaseModel):
    add: list[str] = Field(default_factory=list)
    remove: list[str] = Field(default_factory=list)


class WorkspaceUpdateResult(BaseModel):
    effective_cwd: Optional[str] = None
    effective_add_dirs: list[str] = Field(default_factory=list)
    recreated: bool = False
    message: Optional[str] = None


class AgentChatSession(BaseModel):
    chat_id: str
    engine: str
    session_id: Optional[str] = None
    cwd: Optional[str] = None
    add_dirs: list[str] = Field(default_factory=list)
    permission_mode: Optional[str] = None


class AgentEngineSessionRef(BaseModel):
    session_id: str
    engine: str
    chat_id: str
    user_id: Optional[str] = None
    cwd: Optional[str] = None
