from __future__ import annotations

from abc import ABC, abstractmethod
from typing import AsyncIterator, Optional

from app.client.agent_client.models import (
    AgentChatSession,
    AgentQueryRequest,
    AgentQueryResponse,
    AgentStreamEvent,
    SessionCreateSpec,
    WorkspaceDirsDelta,
    WorkspaceUpdateResult,
)


class AgentClient(ABC):
    """SDK-agnostic agent client interface.

    Business layer should depend on this interface instead of a specific agent SDK.
    """

    @abstractmethod
    async def ensure_chat_session(
        self, chat_id: str, *, desired: Optional[SessionCreateSpec] = None
    ) -> AgentChatSession:
        raise NotImplementedError

    @abstractmethod
    async def stream_query(
        self, request: AgentQueryRequest
    ) -> AsyncIterator[AgentStreamEvent]:
        raise NotImplementedError

    async def query(self, request: AgentQueryRequest) -> AgentQueryResponse:
        """Non-streaming query (default: aggregate stream)."""
        events: list[AgentStreamEvent] = []
        final_text_parts: list[str] = []
        metrics = None
        session_id = None

        async for event in self.stream_query(request):
            events.append(event)
            session_id = session_id or event.session_id
            if event.kind == "text":
                # type: ignore[attr-defined]
                final_text_parts.append(event.text)
            elif event.kind == "metrics":
                metrics = event

        return AgentQueryResponse(
            chat_id=request.chat_id,
            session_id=session_id,
            final_text="".join(final_text_parts) if final_text_parts else None,
            metrics=metrics,
            events=events,
        )

    @abstractmethod
    async def reset_chat(self, chat_id: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def update_workspace(
        self,
        chat_id: str,
        *,
        cwd: str | None = None,
        add_dirs_delta: WorkspaceDirsDelta | None = None,
    ) -> WorkspaceUpdateResult:
        raise NotImplementedError

    @abstractmethod
    async def set_permission_mode(self, chat_id: str, mode: str) -> None:
        raise NotImplementedError

    @abstractmethod
    async def close_chat(self, chat_id: str) -> None:
        raise NotImplementedError

    @abstractmethod
    async def close_all(self) -> None:
        raise NotImplementedError
