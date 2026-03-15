# 测试工具说明

本目录包含项目的测试工具和测试用例。

## 📁 目录结构

```
tests/
├── utils/                      # 测试工具模块
│   ├── __init__.py
│   └── mock_lark_message.py    # Mock飞书消息工具
├── scripts/                    # 测试脚本（位于项目根目录）
│   └── test_message_cli.py     # 命令行测试工具
└── __init__.py
```

## 🚀 快速开始

### 1. 命令行测试

```bash
# 单条消息
uv run python scripts/test_message_cli.py "测试消息"

# 交互模式
uv run python scripts/test_message_cli.py --interactive

# 查看帮助
uv run python scripts/test_message_cli.py --help
```

### 2. 运行单元测试

```bash
# 运行所有测试
pytest tests/ -v

# 运行特定测试模块（如存在）
pytest tests/test_directory_browsing.py -v
pytest tests/test_mcp_loader.py -v
```

## 🛠️ 测试工具模块

### mock_lark_message.py

快速创建Mock飞书消息对象，绕过WebSocket依赖。

**使用示例**:

```python
from tests.utils.mock_lark_message import create_mock_lark_message
from app.models.lark_models import MessageType, ChatType

# 创建简单文本消息
msg = create_mock_lark_message(
    text="你好",
    user_id="ou_test",
    chat_id="oc_test"
)

# 创建群聊消息
msg = create_mock_lark_message(
    text="群聊消息",
    user_id="ou_test",
    chat_id="oc_group",
    chat_type=ChatType.GROUP
)
```

## 📝 测试用例说明

### 当前测试文件

目前tests目录主要包含测试工具，实际的测试用例文件可能位于：
- `tests/test_directory_browsing.py` - 目录浏览功能测试（待创建）
- `tests/test_mcp_loader.py` - MCP配置加载测试（待创建）
- `app/biz/lark_doc_parsers/tests/test_whiteboard_parser_v2.py` - 文档解析测试

### 计划中的测试

基于项目架构，建议添加以下测试：

1. **消息处理测试** (`test_message_tool.py`)
   - 文本消息处理
   - 系统命令处理
   - 未授权用户验证
   - 空消息处理

2. **目录浏览测试** (`test_directory_browsing.py`)
   - 目录遍历防护
   - 工作目录管理
   - 权限验证

3. **MCP加载测试** (`test_mcp_loader.py`)
   - MCP配置解析
   - 服务器自动加载

## 💡 最佳实践

1. **开发新功能时**: 使用命令行工具快速测试
2. **提交代码前**: 运行完整的测试套件
3. **调试问题时**: 使用 `pytest -v -s` 查看详细输出
4. **Mock对象**: 优先使用 `create_mock_lark_message()` 创建测试数据

## 📚 更多文档

详细使用说明请参考: [docs/TEST_TOOL_USAGE.md](../docs/TEST_TOOL_USAGE.md)
