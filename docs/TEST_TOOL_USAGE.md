# 测试工具使用说明

## 📖 概述

本测试工具提供了快速测试飞书机器人功能的方式,**无需启动飞书WebSocket连接**,直接从命令行发送测试消息。

## 🎯 核心功能

1. **单条消息测试**: 一行命令发送测试消息
2. **交互模式**: 连续输入多条消息进行测试
3. **单元测试**: 使用 pytest 进行自动化测试
4. **保留真实逻辑**: 用户验证、工具确认、Claude交互等完全保留

## 🚀 快速开始

### 1. 环境准备

确保已配置 `.env` 文件:

```bash
# Claude Agent 配置
ANTHROPIC_BASE_URL=http://127.0.0.1:3456
ANTHROPIC_AUTH_TOKEN=sk-your-token

# 用户白名单
ALLOWED_USERS=ou_your_user_id,ou_test_user
```

### 2. 命令行测试

#### 方式1: 单条消息测试

```bash
# 测试简单消息
uv run python scripts/test_message_cli.py "你好"

# 测试系统命令
uv run python scripts/test_message_cli.py "/status"
uv run python scripts/test_message_cli.py "/list"

# 指定用户ID
uv run python scripts/test_message_cli.py "测试" --user-id ou_your_id

# 详细日志
uv run python scripts/test_message_cli.py "测试" --verbose
```

#### 方式2: 交互模式

```bash
# 进入交互模式
uv run python scripts/test_message_cli.py --interactive

# 输入命令和消息
> /status
> /list
> 帮我分析这个代码
> quit  # 退出交互模式
```

### 3. 单元测试

```bash
# 运行所有测试
pytest tests/test_message_tool.py -v

# 运行特定测试类
pytest tests/test_message_tool.py::TestMessageMocking -v

# 运行特定测试用例
pytest tests/test_message_tool.py::TestMessageMocking::test_create_text_message -v

# 显示详细输出
pytest tests/test_message_tool.py -v -s
```

## 📝 使用示例

### 测试Claude对话

```bash
# 发送问题给Claude
uv run python scripts/test_message_cli.py "帮我列出当前目录的文件"

# 代码分析
uv run python scripts/test_message_cli.py "分析 app/models/lark_models.py"

# 交互式对话
uv run python scripts/test_message_cli.py -i
> 解释这段代码的作用
> 生成一个Python函数
> quit
```

### 测试系统命令

```bash
# 查看状态
uv run python scripts/test_message_cli.py "/status"

# 列出文件
uv run python scripts/test_message_cli.py "/list"

# 查看会话
uv run python scripts/test_message_cli.py "/sessions"

# 查看帮助
uv run python scripts/test_message_cli.py "/help"
```

### 测试用户权限

```bash
# 白名单用户(正常)
uv run python scripts/test_message_cli.py "测试" --user-id ou_whitelist_user

# 非白名单用户(被拒绝)
uv run python scripts/test_message_cli.py "测试" --user-id ou_unauthorized_user
```

## 🔧 高级用法

### 指定会话类型

```bash
# P2P私聊(默认)
uv run python scripts/test_message_cli.py "测试" --chat-type p2p

# 群聊
uv run python scripts/test_message_cli.py "测试" --chat-type group
```

### 自定义会话ID

```bash
uv run python scripts/test_message_cli.py "测试" --chat-id oc_custom_chat_id
```

### 在代码中使用Mock工具

```python
from tests.utils.mock_lark_message import create_mock_lark_message
from app.models.lark_models import MessageType, ChatType
from app.services.message_service import message_service

# 创建Mock消息
mock_msg = create_mock_lark_message(
    text="测试消息",
    user_id="ou_test_user",
    chat_id="oc_test_chat",
    message_type=MessageType.TEXT,
    chat_type=ChatType.P2P
)

# 处理消息
await message_service.process_user_message(mock_msg)
```

## ⚠️ 注意事项

1. **Claude Agent依赖**
   - 测试涉及Claude对话时,确保Claude Agent服务已启动
   - 检查 `ANTHROPIC_BASE_URL` 和 `ANTHROPIC_AUTH_TOKEN` 配置

2. **用户白名单**
   - 默认使用白名单第一个用户
   - 确保测试用户在 `ALLOWED_USERS` 中

3. **异步等待**
   - 消息处理后需要短暂等待异步任务完成
   - 命令行工具已自动处理,代码中使用需手动等待

4. **日志输出**
   - 测试响应通过日志输出,而非真实发送到飞书
   - 使用 `--verbose` 查看详细日志

## 🐛 常见问题

### Q: 提示"用户未授权"

**A**: 检查 `.env` 中的 `ALLOWED_USERS` 配置,确保测试用户在白名单中。

### Q: Claude Agent无响应

**A**:
1. 检查Claude Agent服务是否启动
2. 检查 `ANTHROPIC_BASE_URL` 配置是否正确
3. 查看详细日志: `--verbose`

### Q: 交互模式无法退出

**A**: 输入以下任一命令退出:
- `quit`
- `exit`
- `q`
- 或按 `Ctrl+C`

## 📚 相关文件

- `tests/utils/mock_lark_message.py` - Mock消息工具
- `scripts/test_message_cli.py` - 命令行工具
- `tests/test_message_tool.py` - 单元测试
- `app/models/lark_models.py` - 消息数据模型
- `app/services/message_service.py` - 消息处理服务

## 💡 最佳实践

1. **开发新功能时**: 使用交互模式快速测试
2. **回归测试**: 运行 pytest 测试套件
3. **调试问题**: 使用 `--verbose` 查看详细日志
4. **CI/CD**: 集成 pytest 到自动化测试流程

## 🎉 示例工作流

```bash
# 1. 启动Claude Agent(另开终端)
# (确保已启动)

# 2. 测试新功能(开发阶段)
uv run python scripts/test_message_cli.py -i
> /status
> 测试新功能消息1
> 测试新功能消息2
> quit

# 3. 运行单元测试(提交前)
pytest tests/test_message_tool.py -v

# 4. 完成开发!
```
