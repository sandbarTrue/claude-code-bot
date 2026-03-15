# Lark Code Bot 架构总览

> 供代码代理与开发者参考的工程指南。所有结论均基于仓库内现有代码与配置推断。

---

## 1. 项目简介、部署与依赖关系

### 1.1 项目定位

Lark Code Bot 是一个集成**飞书（Lark）消息平台**与 **Codeing Agent** 的异步 Python 服务。

- **核心功能**：通过 WebSocket 接收飞书消息，转发到 Claude Code Agent 处理，再将结果回写到飞书
- **典型场景**：开发者通过飞书与 Coding Agent 进行代码协作、文件解析、会话管理
- **部署方式**：待确认（当前为本地 Python 服务启动模式，通过 `main.py`/`run.py` 运行）

参考文件：`README.md:1-47`, `run.py:21-127`

### 1.2 上下游依赖

| 方向 | 依赖 | 协议/方式 | 说明 |
|------|------|-----------|------|
| 上游 | 飞书开放平台 | WebSocket (`lark-oapi`) | 接收用户消息、发送回复 |
| 下游 | Claude Code Agent | HTTP API (`claude-agent-sdk`) | 可选的 Agent 引擎 |
| 下游 | Codevine Agent | HTTP API (`bytedance-dyagent-sdk`) | 可选的 Agent 引擎 |

参考文件：`pyproject.toml:12-16`, `app/client/agent_client_facade.py`

---

## 2. 核心能力

### 2.1 主要功能模块

| 能力 | 说明 | 关键文件 |
|------|------|----------|
| **消息处理** | 飞书消息接收、解析、路由 | `app/handler/lark_ws_handler.py` |
| **系统命令** | `/help`, `/list`, `/dirs`, `/status`, `/sessions`, `/export`, `/rewind`, `/mcp`, `/gitdiff`, `/restart` | `app/services/system_command_strategies/` |
| **文档解析** | 支持 50+ 种飞书文档类型自动解析 | `app/biz/lark_doc_parsers/` |
| **会话管理** | 多用户独立会话、会话切换 | `app/services/session_manager.py`, `app/services/sessions_service.py` |
| **工作目录** | 多目录支持、动态添加/移除 | `app/services/system_command_strategies/dirs_command.py` |
| **工具确认** | 危险操作交互式卡片确认 | `app/services/hooks_service.py` |
| **上下文导出** | 会话内容导出为 Markdown/JSON | `app/services/context_exporter.py` |

### 2.2 异步工作流

```
飞书 WebSocket 消息
    ↓
LarkWsHandler.handle_message_receive (验证白名单)
    ↓
asyncio.create_task → MessageService.process_user_message
    ↓
    ├── 系统命令 → 对应策略处理
    └── 普通对话 → AgentClient.stream_query
                      ↓
                流式响应 → 飞书 HTTP API 发送
```

关键异步点：`app/handler/lark_ws_handler.py:107-110`

---

## 3. 技术栈与工程设置

### 3.1 核心技术栈

| 类别 | 技术 | 版本/说明 |
|------|------|-----------|
| 语言 | Python | 3.12 (`.python-version:1`) |
| 异步框架 | asyncio | 原生支持 |
| 数据模型 | Pydantic | v2.4.0+ |
| 飞书 SDK | lark-oapi | >=1.4.24 |
| Agent SDK | claude-agent-sdk | >=0.1.25 |
| 依赖管理 | uv | 推荐工具 |
| 日志 | structlog + loguru | 结构化日志 |

参考：`pyproject.toml:1-67`

### 3.2 工程配置

- **代码风格**：Black (`line-length = 88`), isort (profile = black)
- **类型检查**：mypy (`python_version = "3.12"`, `disallow_untyped_defs = true`)
- **测试框架**：pytest + pytest-asyncio
- **环境配置**：python-dotenv 从 `.env` 加载

参考：`pyproject.toml:50-63`

---

## 4. 仓库地图

```
lark-code-bot/
├── main.py                          # 外层启动脚本（拉起 run.py 并处理信号）
├── run.py                           # 实际运行入口，LarkClaudeBot 主服务
├── pyproject.toml                   # 项目配置、依赖、工具设置
├── app/
│   ├── handler/                     # 处理器层（飞书入口）
│   │   ├── lark_ws_handler.py       # WebSocket 事件处理
│   │   ├── command_handler.py       # 系统命令处理
│   │   └── card_action_handler.py   # 卡片交互处理
│   ├── services/                    # 服务层（业务编排）
│   │   ├── message_service.py       # 消息路由和处理
│   │   ├── hooks_service.py         # 工具确认管理
│   │   ├── sessions_service.py      # 会话管理
│   │   ├── session_manager.py       # 会话状态管理
│   │   ├── system_command_strategies/   # 系统命令策略
│   │   ├── card_action_strategies/      # 卡片动作策略
│   │   └── tool_handlers/           # 工具处理程序
│   ├── biz/                         # 业务逻辑层
│   │   ├── lark_doc_parsers/        # 文档解析（50+类型）
│   │   └── lark_message_parsers/    # 消息解析
│   ├── client/                      # 客户端层（外部服务适配）
│   │   ├── agent_client_facade.py   # Agent 客户端门面
│   │   ├── agent_client/            # Agent 适配器
│   │   ├── lark_http_api.py         # 飞书 HTTP API 封装
│   │   └── bot_info_provider.py     # 机器人信息
│   ├── models/                      # 数据模型（Pydantic）
│   ├── ui/                          # UI 组件（卡片模板）
│   ├── config/                      # 配置管理
│   │   └── settings.py              # 环境变量配置
│   └── utils/                       # 工具函数
│       ├── logger.py                # 日志配置
│       └── mcp_loader.py            # MCP 配置加载
├── scripts/                         # 脚本工具
│   └── test_message_cli.py          # 消息 Mock CLI
├── tests/                           # 测试文件
│   └── utils/mock_lark_message.py   # Mock 消息工具
├── docs/                            # 文档
└── *.sh                             # 运维脚本（status/restart/stop）
```

---

## 5. 架构抽象与扩展点

### 5.1 核心抽象

| 抽象 | 位置 | 职责 |
|------|------|------|
| **BaseCommand** | `app/services/system_command_strategies/base_command.py` | 系统命令策略基类 |
| **BaseAction** | `app/services/card_action_strategies/base_action.py` | 卡片动作策略基类 |
| **BaseMessageParser** | `app/biz/lark_message_parsers/` | 消息解析器基类 |
| **BaseDocParser** | `app/biz/lark_doc_parsers/` | 文档解析器基类 |
| **AgentClientFacade** | `app/client/agent_client_facade.py` | Agent 客户端统一门面 |

### 5.2 扩展点

- **新增系统命令**：继承 `BaseCommand`，在 `system_command_strategies/` 实现，注册到命令注册表
- **新增卡片交互**：继承 `BaseAction`，在 `card_action_strategies/` 实现
- **新增文档类型解析**：在 `lark_doc_parsers/` 下实现对应解析器
- **新增 Agent 引擎**：在 `agent_client/adapters/` 下新增 adapter，通过 facade 接入
- **新增工具处理器**：继承 `BaseToolHandler`，在 `tool_handlers/` 实现

### 5.3 设计模式

- **策略模式**：系统命令、卡片动作、工具处理
- **注册表模式**：命令、卡片动作、解析器的集中注册
- **门面模式**：`agent_client_facade` 统一 Agent 调用
- **装饰器/工厂模式**：文档块解析与 Agent 适配

---

## 6. 内部/外部依赖

### 6.1 外部服务依赖

| 服务 | 用途 | 配置项 |
|------|------|--------|
| 飞书开放平台 | 消息收发 | `FEISHU_APP_ID`, `FEISHU_APP_SECRET` |
| Claude Agent | AI 对话处理 | `ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN` |
| Codevine Agent | 替代 Agent 引擎 | `CODEVINE_AGENT_SERVICE_BASE_URL` |

### 6.2 数据存储

| 存储 | 用途 | 位置 |
|------|------|------|
| 本地文件系统 | 会话持久化 | `CLAUDE_PROJECTS_DIR` (默认 `~/.claude/projects`) |
| 本地文件系统 | 导出文件暂存 | `EXPORT_TEMP_DIR` (默认 `~/.claude/exports`) |
| 本地文件系统 | MCP 配置 | 当前目录/父目录的 `.mcp.json` |

### 6.3 配置文件

- `.env`：环境变量配置（从 `.env.simple.example` 或 `.env.full.example` 复制）
- `.mcp.json`：MCP 服务器配置

---

## 7. 构建/测试/Lint 工作流

### 7.1 开发命令

```bash
# 安装依赖
uv sync

# 运行服务
uv run python main.py

# 运行测试
pytest
pytest app/biz/lark_doc_parsers/tests/
pytest --cov=app

# 代码质量检查
black .
isort .
mypy app/
```

### 7.2 测试工具

```bash
# Mock 消息 CLI 测试
uv run python scripts/test_message_cli.py "测试消息"
uv run python scripts/test_message_cli.py "/status"
uv run python scripts/test_message_cli.py --interactive
```

参考：`scripts/test_message_cli.py:1-217`, `tests/utils/mock_lark_message.py`

### 7.3 运维脚本

| 脚本 | 功能 |
|------|------|
| `status.sh` | 检查进程状态、配置、日志、环境 |
| `restart.sh` | 优雅重启服务 |
| `restart-quick.sh` | 快速重启（开发模式） |
| `restart-daemon.sh` | 后台运行模式 |
| `stop.sh` | 停止服务 |

### 7.4 当前质量约束

- **类型检查**：mypy `disallow_untyped_defs = true`，函数必须显式声明类型
- **代码风格**：Black `line-length = 88`
- **测试覆盖**：待确认（当前主要为测试工具，单元测试待完善）

---

## 8. 约定与红线

### 8.1 代码规范

1. **数据模型**：所有数据模型必须使用 Pydantic `BaseModel` 定义
2. **类型注解**：函数参数和返回值必须显式添加类型注解
3. **禁用 hasattr**：禁止使用 `hasattr` 运行时内省，鼓励显式结构
4. **日志获取**：所有模块必须通过 `get_logger(__name__)` 获取 logger
5. **异步规范**：Handler 层轻量处理，业务逻辑通过 `asyncio.create_task` 异步执行

参考：`app/utils/logger.py:10-107`, `app/handler/lark_ws_handler.py:107-110`

### 8.2 安全红线

1. **用户白名单**：
   - 私聊：非白名单用户直接收到「无权限」提示
   - 群聊：非白名单用户 @ 机器人时提示「无权限」，否则静默忽略
   - 卡片操作：操作者必须白名单校验通过

2. **工具执行确认**：
   - 所有危险工具调用必须通过 `HooksService` + 飞书交互卡片确认
   - 默认拒绝策略：超时或异常时以拒绝视为安全默认

3. **路径遍历防护**：
   - 目录浏览深度限制：`MAX_BROWSE_DEPTH` (默认 5)
   - 工作目录必须在 `AVAILABLE_DIRECTORIES` 列表中

参考：`app/config/settings.py:80-112`, `app/services/hooks_service.py:111-165`

### 8.3 提交与测试规则

1. **本地检查**：提交前必须执行 `black .`, `isort .`, `mypy app/`
2. **测试验证**：新功能需使用 `test_message_cli.py` 验证
3. **环境隔离**：敏感配置通过 `.env` 管理，不得提交到版本控制

---

## 附录：关键配置速查

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `AGENT_ENGINE` | `claude_code` | Agent 引擎选择 (`claude_code` \| `codevine`) |
| `CLAUDE_AGENT_CWD` | - | Agent 工作目录 |
| `CLAUDE_AGENT_PERMISSION_MODE` | `plan` | Agent 权限模式 |
| `ALLOWED_USERS` | - | 用户白名单（逗号分隔） |
| `GROUP_ONLY_REPLY_WHEN_MENTIONED` | `true` | 群聊仅 @ 时响应 |
| `TOOL_OUTPUT_TRUNCATE_ENABLED` | `true` | 工具输出截断 |
| `SESSIONS_ENABLED` | `true` | 会话管理启用 |
| `EXPORT_ENABLED` | `true` | 导出功能启用 |

完整配置参考：`app/config/settings.py:1-217`

---

> 最后更新：基于仓库代码自动推断生成。如有不符请以实际代码为准。
