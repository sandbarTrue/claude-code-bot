# Lark Code Bot

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

一个集成飞书（Lark）消息平台与 Claude Code Agent 的异步 Python 服务，通过 WebSocket 连接实现实时代码协助。

## 🚀 功能特性

- **实时消息处理**: 基于 WebSocket 的异步消息收发
- **智能文档解析**: 支持 50+ 种飞书文档类型自动解析
- **会话管理**: 多用户独立会话，支持会话切换和管理
- **工具执行确认**: 交互式卡片确认危险操作
- **工作目录管理**: 多目录支持，动态添加/移除
- **群聊支持**: 智能@识别和群聊消息过滤
- **Mock测试**: 内置mock用户消息功能，支持模型自测闭环
- **系统命令**: 丰富的系统命令（/list, /dirs, /status, /sessions, /restart等）

## 🛠️ 技术架构

### 分层架构
```
┌─────────────────────────────────────────────────────────────┐
│                        Handler Layer                         │
│  - lark_ws_handler.py (WebSocket事件处理)                   │
│  - command_handler.py (系统命令处理)                         │
│  - card_action_handler.py (卡片交互处理)                    │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                        Service Layer                         │
│  - message_service.py (消息路由和处理)                       │
│  - hooks_service.py (工具确认管理)                          │
│  - sessions_service.py (会话管理)                          │
│  - card_action_strategies/ (卡片动作策略)                   │
│  - system_command_strategies/ (系统命令策略)                │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                         Business Layer                       │
│  - lark_doc_parsers/ (文档解析，50+类型)                     │
│  - lark_message_parsers/ (消息解析)                         │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                         Client Layer                         │
│  - agent_client/ (Claude Code Agent客户端)                  │
│  - lark_http_api.py (飞书HTTP API)                         │
└─────────────────────────────────────────────────────────────┘
```

### 核心流程
1. **飞书WebSocket** → 接收用户消息（通过lark-oapi SDK）
2. **LarkWsHandler** → 验证用户并分发事件
3. **MessageService** → 解析和路由消息
4. **ClaudeAgentClient** → 转发到 Claude Code Agent
5. **HooksService** → 处理工具确认和用户交互
6. **响应** → 通过飞书HTTP API发送回复

## 🚀 快速开始

### 环境要求
- Python 3.10+
- [uv](https://docs.astral.sh/uv/)（依赖管理工具）
- [Claude Code CLI](https://docs.anthropic.com/en/docs/claude-code) 已安装并配置

### 安装依赖
```bash
# 使用uv安装依赖（推荐）
uv sync
```

### 配置环境
1. 复制环境变量模板：
```bash
# 简单配置
cp .env.simple.example .env

# 或完整配置
cp .env.full.example .env
```

2. 编辑 `.env` 文件，填写必要配置：
```bash
# 飞书配置
FEISHU_APP_ID=your_app_id
FEISHU_APP_SECRET=your_app_secret

# Claude Agent配置
ANTHROPIC_BASE_URL=http://127.0.0.1:3456
ANTHROPIC_AUTH_TOKEN=your-anthropic-token
CLAUDE_AGENT_CWD=./workspace

# 用户白名单（可选，留空则不限制）
ALLOWED_USERS=ou_xxx,ou_yyy
ENABLE_USER_WHITELIST=true
```

### 运行服务
```bash
# 使用uv运行
uv run python main.py

# 或者直接运行
python main.py
```

## 📋 系统命令

| 命令 | 描述 |
|------|------|
| `/help` | 显示帮助信息 |
| `/clear` | 清除当前会话历史 |
| `/list` | 显示可配置的工作目录列表 |
| `/dirs` | 查看当前工作空间中的附加目录 |
| `/status` | 查看当前服务状态 |
| `/sessions` | 查看历史会话列表 |
| `/export` | 导出当前会话上下文 |
| `/mode` | 修改权限模式 |
| `/mcp` | 查看当前环境下的MCP配置 |
| `/model` | 选择模型 |
| `/rewind` | 硬撤回当前未提交的变更 |
| `/gitdiff` | 查看当前分支的Git变更 |
| `/slash` | 执行特殊的Slash命令 |
| `/notes` | 笔记管理 |
| `/restart` | 重启服务进程 |

## 🧪 测试工具

### Mock消息测试
项目提供了mock用户消息的功能，支持模型自测闭环：

```bash
# 使用测试CLI工具
python scripts/test_message_cli.py

# 查看测试工具使用文档
cat docs/TEST_TOOL_USAGE.md
```

### 运行测试
```bash
# 运行所有测试
pytest

# 运行特定测试
pytest app/biz/lark_doc_parsers/tests/

# 带覆盖率运行
pytest --cov=app
```

## 🔧 开发指南

### 代码规范
- 使用 **Pydantic BaseModel** 定义所有数据模型
- 函数参数和返回值必须使用强类型
- 禁止使用 `hasattr` 运行时内省
- 遵循 **代码简洁之道**：高内聚、低耦合
- 及时抽象，避免面条代码

### 代码质量检查
```bash
# 代码格式化
black .

# 导入排序
isort .

# 类型检查
mypy app/

# 运行测试
pytest
```

### 设计模式
项目大量使用以下设计模式：
- **策略模式**: 系统命令和卡片动作处理
- **注册表模式**: 解析器、命令、动作注册
- **装饰器模式**: 文档块类型解析器
- **工厂模式**: 并行解析管理

## 📁 项目结构

```
lark-code-bot/
├── app/                          # 主应用代码
│   ├── handler/                  # 处理器层
│   ├── services/                 # 服务层
│   ├── client/                   # 客户端层
│   ├── biz/                      # 业务逻辑层
│   ├── models/                   # 数据模型
│   ├── ui/                       # UI组件（卡片等）
│   └── utils/                    # 工具函数
├── scripts/                      # 脚本工具
├── tests/                        # 测试文件
├── docs/                         # 文档
├── .env.simple.example           # 环境变量模板（简单版）
├── .env.full.example             # 环境变量模板（完整版）
├── pyproject.toml                # 项目配置
├── main.py                       # 服务入口
└── run.py                        # 实际运行入口
```

## 🔐 安全配置

### 用户白名单
通过 `ALLOWED_USERS` 环境变量控制访问用户，设置 `ENABLE_USER_WHITELIST=false` 可禁用白名单验证。

### 危险命令拦截
自动拦截 rm、sudo 等危险命令

### 工具执行确认
所有工具执行都需要用户通过交互式卡片确认

## 📄 文档解析支持

支持自动解析的飞书文档类型：
- 文档（doc、docx）
- 表格（sheet）
- 幻灯片（slide）
- 思维导图（mindnote）
- 多维表格（bitable）
- 以及 50+ 其他类型...

## 📜 License

本项目基于 [MIT License](LICENSE) 开源。

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

### 贡献者
- 所有为本项目做出贡献的开发者

## 📚 相关资源

- [Claude Code 官方文档](https://docs.anthropic.com/en/docs/claude-code)
- [飞书开放平台](https://open.feishu.cn/)
