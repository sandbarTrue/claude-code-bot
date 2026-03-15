from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class ApprovalDecision(str, Enum):
    allow = "allow"
    deny = "deny"


class ToolApprovalRequest(BaseModel):
    chat_id: str
    user_id: str
    tool_call_id: str
    tool_name: str
    tool_input: dict[str, Any] = Field(default_factory=dict)
    session_id: Optional[str] = None
    risk_level: str = "unknown"  # e.g. low/high


class ToolApprovalDecision(BaseModel):
    decision: ApprovalDecision
    reason: str = ""
    updated_input: Optional[dict[str, Any]] = None
