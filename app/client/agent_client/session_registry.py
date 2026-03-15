from __future__ import annotations

from typing import Optional

from app.client.agent_client.models import AgentChatSession, AgentEngineSessionRef


class SessionRegistry:
    """In-memory mapping between business chat_id and engine session_id."""

    def __init__(self) -> None:
        self._chat_sessions: dict[str, AgentChatSession] = {}
        self._engine_sessions: dict[str, AgentEngineSessionRef] = {}

    def get_chat_session(self, chat_id: str) -> Optional[AgentChatSession]:
        return self._chat_sessions.get(chat_id)

    def upsert_chat_session(self, session: AgentChatSession) -> None:
        self._chat_sessions[session.chat_id] = session

    def register_engine_session(self, ref: AgentEngineSessionRef) -> None:
        self._engine_sessions[ref.session_id] = ref

    def get_engine_session(self, session_id: str) -> Optional[AgentEngineSessionRef]:
        return self._engine_sessions.get(session_id)

    def clear_chat(self, chat_id: str) -> None:
        self._chat_sessions.pop(chat_id, None)

    def clear_all(self) -> None:
        self._chat_sessions.clear()
        self._engine_sessions.clear()
