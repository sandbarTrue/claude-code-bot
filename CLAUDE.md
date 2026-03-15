# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Quick commands

### Install deps
```bash
uv sync
```

### Run the bot
```bash
uv run python main.py
```

### Format / imports / types
```bash
black .
isort .
mypy app/
```

### Tests
```bash
pytest
pytest --cov=app
pytest app/biz/lark_doc_parsers/tests/
```

Run a single test (examples from `docs/TEST_TOOL_USAGE.md`):
```bash
pytest tests/test_message_tool.py -v
pytest tests/test_message_tool.py::TestMessageMocking -v
pytest tests/test_message_tool.py::TestMessageMocking::test_create_text_message -v
```

### Local “no WebSocket” smoke testing
This CLI sends mock messages through the same internal pipeline without connecting to Feishu WS.
```bash
uv run python scripts/test_message_cli.py --interactive
uv run python scripts/test_message_cli.py "/status"
```

---

## Architecture: where to start reading

### Runtime entrypoints
- `main.py` — launches `run.py` as a child process and forwards signals
- `run.py` — initializes the bot runtime and starts the Lark WebSocket client

### Hot paths
- WebSocket handlers:
  - `app/handler/lark_ws_handler.py::handle_message_receive`
  - `app/handler/lark_ws_handler.py::handle_card_action`
- Core orchestration:
  - `app/services/message_service.py` — routes messages, runs system commands, forwards to the agent, streams updates back to Lark
- Lark API wrapper:
  - `app/client/lark_http_api.py` — sends text and updates interactive cards
- Agent boundary (Claude Code Agent SDK integration):
  - `app/client/agent_client_facade.py` — global `agent_client` with per-chat session registry
  - `app/client/agent_client/adapters/claude_code/client.py` — adapter that talks to `claude-agent-sdk` and streams events
- UI/cards:
  - `app/services/run_execution_card.py` — builds/updates the “run execution” card while streaming
  - `app/ui/cards/tool_approval_card.py` — builds the tool approval card (used by `HooksService`)

### Message → agent → response (sequence)
```mermaid
sequenceDiagram
  participant U as User
  participant WS as Lark WS
  participant H as lark_ws_handler
  participant MS as MessageService
  participant AC as AgentClient
  participant HTTP as LarkHttpApi

  U->>WS: send message
  WS->>H: handle_message_receive
  H->>MS: process_user_message(LarkMessage)
  alt system command (/...)
    MS->>MS: SystemCommandRegistry dispatch
    MS->>HTTP: send_text / update card
  else normal message
    MS->>AC: stream_query(...)
    loop stream events
      AC-->>MS: text/thinking/tool_call/tool_result
      MS->>HTTP: send_text / update run card
    end
  end

  U->>WS: click interactive card
  WS->>H: handle_card_action
  H->>MS: process_card_action(...)
```

---

## Extension points (how to change behavior)

### Add a new system command (`/foo`)
- Implement a strategy in: `app/services/system_command_strategies/`
- Register it in the default list:
  - `app/services/system_command_strategies/system_command_registry.py::_register_default_commands()`

### Add a new interactive card action (button callback)
- Implement an action in: `app/services/card_action_strategies/`
- Register it in the default list:
  - `app/services/card_action_strategies/action_registry.py::_register_default_actions()`

### Add a new message parser (new Lark message type)
- Implement parser in: `app/biz/lark_message_parsers/`
- Wire it into the parser map in: `app/services/message_service.py` (parser selection happens in `MessageService`)

### Adjust tool permission / approval behavior
- Approval UI + waiting for user decisions:
  - `app/services/hooks_service.py`
  - `app/ui/cards/tool_approval_card.py`
- Permission decision plumbing is part of the agent adapter:
  - `app/client/agent_client/adapters/claude_code/client.py` (uses a permission handler factory)

---

## Runtime configuration (dev-relevant)
Source of truth: `app/config/settings.py`.

### Credentials
- Feishu:
  - `FEISHU_APP_ID`, `FEISHU_APP_SECRET`
- Claude / Agent:
  - `ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN`

### Agent workspace / permissions
- `CLAUDE_AGENT_CWD`
- `CLAUDE_AGENT_PERMISSION_MODE`
- Optional: `CLAUDE_CLI_PATH`

### Access control
- `ALLOWED_USERS`
- `ENABLE_USER_WHITELIST`

### Group chat behavior
- `GROUP_ONLY_REPLY_WHEN_MENTIONED`
- `GROUP_IGNORE_ALL_MESSAGES`
- `GROUP_HIDE_TOOL_EXECUTION`

### Tool output controls
- Truncation:
  - `TOOL_OUTPUT_TRUNCATE_ENABLED`, `TOOL_OUTPUT_SHORT_MAX`, `TOOL_OUTPUT_MEDIUM_MAX`, `TOOL_OUTPUT_LONG_MAX`
- Per-tool filtering:
  - `TOOL_OUTPUT_FILTER_ENABLED`, `TOOL_OUTPUT_FILTERED_TOOLS`, `TOOL_OUTPUT_FILTER_MODE`

---

## Docs to reference (avoid duplicating)
- `README.md` — overview and system commands list
- `docs/TEST_TOOL_USAGE.md` — CLI mock tool usage and pytest single-test examples
