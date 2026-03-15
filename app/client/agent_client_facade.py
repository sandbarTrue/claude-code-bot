from __future__ import annotations

"""A small facade to expose a global AgentClient instance.

We keep this separate so existing modules can gradually migrate away from
`app.client.claude_client` without large-scale import churn.
"""

from app.client.agent_client.adapters.claude_code.client import ClaudeAgentClient
from app.client.agent_client.session_registry import SessionRegistry

_registry = SessionRegistry()


def _init_agent_client():
    return ClaudeAgentClient(registry=_registry)


agent_client = _init_agent_client()


def get_session_registry() -> SessionRegistry:
    """Expose the in-memory SessionRegistry (primarily for debugging/compat)."""
    return _registry
