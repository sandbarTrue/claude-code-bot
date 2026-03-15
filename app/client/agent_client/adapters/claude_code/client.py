from __future__ import annotations

import json
import os
import time
from typing import Any, AsyncIterator, Optional

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    HookContext,
    HookMatcher,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ThinkingBlock,
    ToolPermissionContext,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)

from app.client.agent_client.base import AgentClient
from app.client.agent_client.models import (
    AgentCapabilities,
    AgentChatSession,
    AgentEngineSessionRef,
    AgentErrorEvent,
    AgentQueryRequest,
    AgentResultMetricsEvent,
    AgentSessionInitEvent,
    AgentStreamEvent,
    AgentTextEvent,
    AgentThinkingEvent,
    AgentToolCallEvent,
    AgentToolResultEvent,
    SessionCreateMode,
    SessionCreateSpec,
    ToolDisplayHint,
    ToolDisplayMode,
    WorkspaceDirsDelta,
    WorkspaceUpdateResult,
)
from app.client.agent_client.session_registry import SessionRegistry
from app.config import settings
from app.services.agent_approval_models import ToolApprovalRequest
from app.services.hooks_service import hooks_service
from app.services.notes_service import notes_service
from app.services.tool_handlers import handle_ask_user_question, handle_exit_plan_mode
from app.services.tool_handlers.factory import PermissionHandlerFactory
from app.utils.file_storage import FileStorageHelper
from app.utils.logger import get_logger
from app.utils.mcp_loader import load_mcp_config
from app.utils.setting_sources_loader import load_setting_sources

logger = get_logger(__name__)


def _new_options(
    *,
    cwd: Optional[str] = None,
    add_dirs: Optional[list[str]] = None,
    resume: Optional[str] = None,
    fork_session: bool = False,
    can_use_tool=None,
    hooks=None,
    model: Optional[str] = None,
    fallback_model: Optional[str] = None,
) -> ClaudeAgentOptions:
    """Create ClaudeAgentOptions with model selection support.

    Args:
        cwd: Working directory for the agent
        add_dirs: Additional directories to add
        resume: Session ID to resume
        fork_session: Whether to fork the session
        can_use_tool: Tool permission callback
        hooks: Hook configurations
        model: Model to use (e.g., "opus", "sonnet", "haiku", or full model name).
               If None, uses CLAUDE_AGENT_MODEL from settings.
        fallback_model: Fallback model if primary model fails.
                       If None, uses CLAUDE_AGENT_FALLBACK_MODEL from settings.

    Returns:
        ClaudeAgentOptions configured with the specified parameters
    """
    # Use per-request model if provided, otherwise fall back to global settings
    effective_model = model if model is not None else settings.CLAUDE_AGENT_MODEL
    effective_fallback_model = (
        fallback_model
        if fallback_model is not None
        else settings.CLAUDE_AGENT_FALLBACK_MODEL
    )

    return ClaudeAgentOptions(
        can_use_tool=can_use_tool,
        permission_mode=settings.CLAUDE_AGENT_PERMISSION_MODE,
        cwd=cwd,
        add_dirs=add_dirs or [],
        resume=resume,
        fork_session=fork_session,
        cli_path=settings.CLAUDE_CLI_PATH,
        mcp_servers=load_mcp_config(cwd or settings.CLAUDE_AGENT_CWD) or {},
        setting_sources=load_setting_sources(cwd or settings.CLAUDE_AGENT_CWD),
        hooks=hooks or {},
        model=effective_model,
        fallback_model=effective_fallback_model,
    )


class ClaudeAgentClient(AgentClient):
    """AgentClient implementation backed by Claude Code Agent SDK."""

    ENGINE_NAME = "claude_code"

    def __init__(
        self,
        *,
        default_cwd: str | None = None,
        registry: SessionRegistry | None = None,
    ) -> None:
        os.environ["ANTHROPIC_BASE_URL"] = settings.ANTHROPIC_BASE_URL
        os.environ["ANTHROPIC_AUTH_TOKEN"] = settings.ANTHROPIC_AUTH_TOKEN

        self._default_cwd = default_cwd or settings.CLAUDE_AGENT_CWD

        self._clients: dict[str, ClaudeSDKClient] = {}
        self._file_storages: dict[str, FileStorageHelper] = {}
        self._tool_id_to_name: dict[str, str] = {}
        self._registry = registry or SessionRegistry()

    async def _handle_use_tool(
        self,
        tool_name: str,
        input_params: dict[str, Any],
        context: ToolPermissionContext,
    ):
        # Reuse existing permission handlers for now; later we will decouple HooksService return types.
        permission_handler = PermissionHandlerFactory.create_handler(tool_name)
        return await permission_handler.handle_permission(input_params, context)

    async def _handle_stop_memory_extraction(
        self, input_data: dict[str, Any], tool_use_id: str | None, context: HookContext
    ) -> dict[str, Any]:
        try:
            session_id = input_data.get("session_id")
            transcript_path = input_data.get("transcript_path")
            cwd = input_data.get("cwd")

            if not session_id:
                return {"async_": True}

            ref = self._registry.get_engine_session(session_id)
            if not ref or not ref.chat_id or not ref.user_id:
                logger.warning(
                    "Stop hook missing mapping - session=%s transcript=%s cwd=%s",
                    session_id,
                    transcript_path,
                    cwd,
                )
                return {"async_": True}

            return await notes_service.trigger_memory_extraction(
                session_id=session_id,
                transcript_path=transcript_path,
                cwd=cwd,
                chat_id=ref.chat_id,
                user_id=ref.user_id,
            )
        except Exception as e:
            logger.error("Stop hook memory extraction failed: %s", e, exc_info=True)
            return {"async_": True}

    def _build_hooks(self) -> dict[str, Any]:
        stop_hooks = (
            [
                HookMatcher(
                    matcher=None,
                    hooks=[self._handle_stop_memory_extraction],
                    timeout=300000.0,
                )
            ]
            if settings.MEMORY_EXTRACTION_ENABLED
            else []
        )

        return {
            "PreToolUse": [
                HookMatcher(
                    matcher="ExitPlanMode",
                    hooks=[handle_exit_plan_mode],
                    timeout=600000.0,
                ),
                HookMatcher(
                    matcher="AskUserQuestion",
                    hooks=[handle_ask_user_question],
                    timeout=600000.0,
                ),
            ],
            "Stop": stop_hooks,
        }

    async def _init_client(
        self, chat_id: str, options: ClaudeAgentOptions
    ) -> ClaudeSDKClient:
        client = ClaudeSDKClient(options=options)
        await client.__aenter__()
        self._clients[chat_id] = client
        await self._initialize_file_storage(chat_id)
        return client

    async def _initialize_file_storage(self, chat_id: str) -> None:
        client = self._clients.get(chat_id)
        if not client or not client.options.cwd:
            return
        helper = FileStorageHelper(client.options.cwd)
        self._file_storages[chat_id] = helper
        await helper.initialize()

    async def ensure_chat_session(
        self, chat_id: str, *, desired: Optional[SessionCreateSpec] = None
    ) -> AgentChatSession:
        if chat_id in self._clients:
            existing = self._registry.get_chat_session(chat_id)
            if existing:
                return existing
            client = self._clients[chat_id]
            session = AgentChatSession(
                chat_id=chat_id,
                engine=self.ENGINE_NAME,
                session_id=None,
                cwd=client.options.cwd,
                add_dirs=list(client.options.add_dirs or []),
                permission_mode=str(client.options.permission_mode),
            )
            self._registry.upsert_chat_session(session)
            return session

        spec = desired or SessionCreateSpec(
            mode=SessionCreateMode.new, cwd=self._default_cwd
        )

        if spec.mode == SessionCreateMode.resume:
            options = _new_options(
                resume=spec.resume_session_id,
                fork_session=spec.fork_session,
                can_use_tool=self._handle_use_tool,
                hooks=self._build_hooks(),
                model=spec.model,
                fallback_model=spec.fallback_model,
            )
        else:
            options = _new_options(
                cwd=spec.cwd or self._default_cwd,
                add_dirs=spec.add_dirs,
                can_use_tool=self._handle_use_tool,
                hooks=self._build_hooks(),
                model=spec.model,
                fallback_model=spec.fallback_model,
            )

        await self._init_client(chat_id, options)
        session = AgentChatSession(
            chat_id=chat_id,
            engine=self.ENGINE_NAME,
            session_id=None,
            cwd=options.cwd,
            add_dirs=list(options.add_dirs or []),
            permission_mode=str(options.permission_mode),
        )
        self._registry.upsert_chat_session(session)
        return session

    def _tool_display_hint(self, tool_name: str) -> ToolDisplayHint:
        cfg = settings.TOOL_OUTPUT_FILTER_CONFIG
        if not cfg.get("enabled"):
            return ToolDisplayHint(mode=ToolDisplayMode.full)

        filtered = set(cfg.get("filtered_tools") or [])
        if tool_name not in filtered:
            return ToolDisplayHint(mode=ToolDisplayMode.full)

        mode = cfg.get("filter_mode")
        if mode == "silent":
            return ToolDisplayHint(mode=ToolDisplayMode.silent)

        return ToolDisplayHint(
            mode=ToolDisplayMode.simplified,
            max_length=cfg.get("simplified_max_length"),
        )

    async def stream_query(
        self, request: AgentQueryRequest
    ) -> AsyncIterator[AgentStreamEvent]:
        # Create session spec with model parameters from request
        session_spec = SessionCreateSpec(
            mode=SessionCreateMode.new,
            model=request.model,
            fallback_model=request.fallback_model,
        )
        await self.ensure_chat_session(request.chat_id, desired=session_spec)
        client = self._clients[request.chat_id]

        try:
            await client.query(request.input_text)
            async for message in client.receive_response():
                if isinstance(message, SystemMessage) and message.subtype == "init":
                    session_id = message.data.get("session_id")
                    slash_commands = message.data.get("slash_commands", []) or []

                    # Register mappings for Stop hook
                    if session_id:
                        self._registry.register_engine_session(
                            AgentEngineSessionRef(
                                session_id=session_id,
                                engine=self.ENGINE_NAME,
                                chat_id=request.chat_id,
                                user_id=request.user_id,
                                cwd=client.options.cwd,
                            )
                        )

                        chat_session = self._registry.get_chat_session(request.chat_id)
                        if chat_session:
                            chat_session.session_id = session_id
                            self._registry.upsert_chat_session(chat_session)

                    yield AgentSessionInitEvent(
                        chat_id=request.chat_id,
                        session_id=session_id or "",
                        cwd=client.options.cwd,
                        add_dirs=list(client.options.add_dirs or []),
                        capabilities=AgentCapabilities(
                            supports_resume=True,
                            supports_fork_session=True,
                            supports_permission_mode=True,
                            supports_slash_commands=True,
                        ),
                        discovered_slash_commands=list(slash_commands),
                    )
                    continue

                if isinstance(message, ResultMessage):
                    usage = message.usage or None
                    total_tokens = None
                    if isinstance(usage, dict):
                        total_tokens = 0
                        has_value = False
                        for key in (
                            "input_tokens",
                            "output_tokens",
                            "cache_read_input_tokens",
                            "cache_creation_input_tokens",
                        ):
                            val = usage.get(key)
                            if isinstance(val, int):
                                total_tokens += val
                                has_value = True
                        total_tokens = total_tokens if has_value else None

                    yield AgentResultMetricsEvent(
                        chat_id=request.chat_id,
                        session_id=None,
                        duration_ms=message.duration_ms,
                        total_tokens=total_tokens,
                        raw_usage=usage,
                    )
                    continue

                if isinstance(message, (AssistantMessage, UserMessage)):
                    content = message.content
                    if isinstance(content, str):
                        yield AgentTextEvent(
                            chat_id=request.chat_id,
                            session_id=None,
                            text=content,
                            markdown=True,
                        )
                        continue

                    if isinstance(content, list):
                        for block in content:
                            if isinstance(block, TextBlock):
                                yield AgentTextEvent(
                                    chat_id=request.chat_id,
                                    session_id=None,
                                    text=block.text,
                                    markdown=True,
                                )
                            elif isinstance(block, ThinkingBlock):
                                yield AgentThinkingEvent(
                                    chat_id=request.chat_id,
                                    session_id=None,
                                    thinking=block.thinking,
                                )
                            elif isinstance(block, ToolUseBlock):
                                tool_name = block.name
                                self._tool_id_to_name[block.id] = tool_name

                                # Keep legacy hooks_service behavior for now
                                if request.user_id:
                                    hooks_service.set_tool_request(
                                        ToolApprovalRequest(
                                            tool_name=tool_name,
                                            tool_input=block.input or {},
                                            tool_call_id=block.id,
                                            chat_id=request.chat_id,
                                            user_id=request.user_id,
                                        )
                                    )

                                hint = self._tool_display_hint(tool_name)

                                yield AgentToolCallEvent(
                                    chat_id=request.chat_id,
                                    session_id=None,
                                    tool_call_id=block.id,
                                    tool_name=tool_name,
                                    tool_input=block.input or {},
                                    display_hint=hint,
                                )
                            elif isinstance(block, ToolResultBlock):
                                tool_name = self._tool_id_to_name.get(block.tool_use_id)
                                hint = self._tool_display_hint(tool_name or "")
                                yield AgentToolResultEvent(
                                    chat_id=request.chat_id,
                                    session_id=None,
                                    tool_call_id=block.tool_use_id,
                                    tool_name=tool_name,
                                    content=block.content,
                                    is_error=bool(block.is_error),
                                    display_hint=hint,
                                )
        except Exception as e:
            logger.error("Claude agent query failed: %s", e, exc_info=True)
            yield AgentErrorEvent(
                chat_id=request.chat_id,
                session_id=None,
                message=f"Claude 执行失败: {e}",
                exception_type=type(e).__name__,
            )

    async def reset_chat(self, chat_id: str) -> bool:
        try:
            client = self._clients.get(chat_id)
            if client:
                # Preserve model settings when resetting
                options = _new_options(
                    cwd=client.options.cwd,
                    add_dirs=list(client.options.add_dirs or []),
                    can_use_tool=self._handle_use_tool,
                    hooks=self._build_hooks(),
                    model=client.options.model,
                    fallback_model=client.options.fallback_model,
                )
            else:
                options = _new_options(
                    cwd=self._default_cwd,
                    can_use_tool=self._handle_use_tool,
                    hooks=self._build_hooks(),
                )

            await self._init_client(chat_id, options)
            self._registry.clear_chat(chat_id)
            self._registry.upsert_chat_session(
                AgentChatSession(
                    chat_id=chat_id,
                    engine=self.ENGINE_NAME,
                    session_id=None,
                    cwd=options.cwd,
                    add_dirs=list(options.add_dirs or []),
                    permission_mode=str(options.permission_mode),
                )
            )
            return True
        except Exception as e:
            logger.error("Reset chat failed: %s", e, exc_info=True)
            return False

    async def update_workspace(
        self,
        chat_id: str,
        *,
        cwd: str | None = None,
        add_dirs_delta: WorkspaceDirsDelta | None = None,
    ) -> WorkspaceUpdateResult:
        try:
            await self.ensure_chat_session(chat_id)
            client = self._clients[chat_id]

            new_cwd = cwd or client.options.cwd or self._default_cwd
            dirs = set(client.options.add_dirs or [])
            if add_dirs_delta:
                dirs |= set(add_dirs_delta.add)
                dirs -= set(add_dirs_delta.remove)

            # Preserve model settings when updating workspace
            options = _new_options(
                cwd=new_cwd,
                add_dirs=list(dirs),
                can_use_tool=self._handle_use_tool,
                hooks=self._build_hooks(),
                model=client.options.model,
                fallback_model=client.options.fallback_model,
            )
            await self._init_client(chat_id, options)

            session = AgentChatSession(
                chat_id=chat_id,
                engine=self.ENGINE_NAME,
                session_id=None,
                cwd=new_cwd,
                add_dirs=list(dirs),
                permission_mode=str(options.permission_mode),
            )
            self._registry.upsert_chat_session(session)

            return WorkspaceUpdateResult(
                effective_cwd=new_cwd,
                effective_add_dirs=list(dirs),
                recreated=True,
            )
        except Exception as e:
            logger.error("Update workspace failed: %s", e, exc_info=True)
            return WorkspaceUpdateResult(recreated=False, message=str(e))

    async def set_permission_mode(self, chat_id: str, mode: str) -> None:
        await self.ensure_chat_session(chat_id)
        await self._clients[chat_id].set_permission_mode(mode)

        session = self._registry.get_chat_session(chat_id)
        if session:
            session.permission_mode = mode
            self._registry.upsert_chat_session(session)

    async def close_chat(self, chat_id: str) -> None:
        client = self._clients.pop(chat_id, None)
        self._file_storages.pop(chat_id, None)
        if not client:
            return
        if hasattr(client, "aclose"):
            await client.aclose()
        else:
            await client.__aexit__(None, None, None)

    async def close_all(self) -> None:
        for chat_id in list(self._clients.keys()):
            try:
                await self.close_chat(chat_id)
            except Exception:
                logger.warning(
                    "Failed to close chat client: %s", chat_id, exc_info=True
                )
        self._registry.clear_all()

    async def save_resource(
        self,
        chat_id: str,
        resource_name: str,
        resource_type,
        content: bytes,
    ) -> Optional[str]:
        helper = self._file_storages.get(chat_id)
        if not helper:
            return None
        return await helper.save_resource(content, resource_name, resource_type)
