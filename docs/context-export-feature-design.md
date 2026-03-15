# 上下文导出功能技术设计文档

## 1. 概述

本文档描述如何在飞书 Code Bot 中实现 Claude Agent 会话上下文的导出功能。

**核心需求**：
1. **导出时保存到本地** - Markdown 文件存储在临时目录
2. **飞书回复时发送文件** - 将 Markdown 文件发送给用户下载

**核心原则**：基于项目现有的 `SessionsService` 复用解析逻辑，确保导出内容与会话恢复时读取的内容完全一致。

## 2. 需求分析

### 2.1 功能需求

| 需求 | 描述 |
|--------|------|
| **导出对话历史** | 导出完整的用户与 Claude 对话记录 |
| **导出项目上下文** | 导出会话涉及的所有文件、目录结构 |
| **导出工具执行记录** | 导出所有 Bash 命令、Read/Write/Edit 操作 |
| **导出格式** | 支持 Markdown、JSON 两种格式 |
| **文件发送** | 导出完成后发送文件到飞书供用户下载 |

### 2.2 用户故事

```
作为开发者，
我希望能导出与 Claude 的对话历史，
保存为 Markdown 文件，
然后通过飞书发送给我下载。

验收标准：
- 可以通过命令 `/export` 导出当前会话（默认 Markdown 格式）
- 导出文件保存到本地临时目录
- 导出完成后通过飞书发送文件消息，供用户点击下载
- 导出内容清晰易读，包含时间戳
```

## 3. 技术方案

### 3.1 现有代码分析

项目已有完整的会话管理功能：

| 现有模块 | 文件 | 功能 |
|----------|------|------|
| **会话服务** | `app/services/sessions_service.py` | 会话列表、详情、历史消息读取 |
| **会话命令** | `app/services/system_command_strategies/sessions_command.py` | `/sessions` 命令处理 |
| **会话动作** | `app/services/card_action_strategies/session_actions.py` | 恢复会话、显示详情 |

### 3.2 架构设计

```
┌─────────────────────────────────────────────────────┐
│                   Lark Code Bot                         │
├─────────────────────────────────────────────────────┤
│                                                        │
│  ┌──────────────┐        ┌──────────────────┐       │
│  │  Command     │        │   Exporter    │       │
│  │  Handler     │──────▶│   Service     │       │
│  │  /export     │        │              │       │
│  └──────────────┘        └──────────────────┘       │
│         │                       │                    │
│         │              ┌────────┴────────┐          │
│         ▼              ▼                 ▼          │
│  ┌─────────────┐ ┌──────────┐ ┌───────────┐   │
│  │  Markdown   │ │   JSON   │ │   File      │ │
│  │  Formatter  │ │Formatter │ │   Uploader   │ │
│  └─────────────┘ └──────────┘ └───────────┘   │
│                                                       │
└───────────────────────────────────────────────────────┘
```

### 3.3 核心模块设计

#### 3.3.1 需要新增的模块

| 模块 | 文件 | 功能 |
|--------|------|------|
| **FileUploader** | `app/services/file_uploader.py` | 上传文件到飞书 |
| **ExportFormatter** | `app/services/exporters/markdown_exporter.py` | Markdown 格式化 |
| **ExportFormatter** | `app/services/exporters/json_exporter.py` | JSON 格式化 |
| **ExportCommandStrategy** | `app/services/system_command_strategies/export_command.py` | `/export` 命令 |

#### 3.3.2 FileUploader 服务

飞书文件上传使用 `tenant_access_token`，复用现有的 `lark_http_client`：

```python
# app/services/file_uploader.py

from lark_oapi.api.im.v1 import CreateFileRequest, CreateFileRequestBody, CreateMessageRequestBody, CreateMessageRequest
from pathlib import Path
from app.config import settings
from app.client.lark_http_api import lark_http_client
from app.utils.logger import get_logger

logger = get_logger(__name__)

class FileUploader:
    """文件上传服务"""

    async def upload_and_send_file(
        self,
        chat_id: str,
        file_path: str,
        filename: str
    ) -> bool:
        """
        上传文件并发送给用户

        飞书文件上传流程：
        1. POST /open-apis/im/v1/files 上传文件，获取 file_key
        2. POST /open-apis/im/v1/messages 发送文件消息（使用 file_key）

        Args:
            chat_id: 聊天 ID
            file_path: 本地文件路径
            filename: 文件名

        Returns:
            上传成功返回 True
        """
        try:
            # 验证文件存在且大小合理
            file = Path(file_path)
            if not file.exists():
                logger.error(f"文件不存在: {file_path}")
                return False

            file_size = file.stat().st_size
            max_size = 100 * 1024 * 1024  # 飞书限制 100MB
            if file_size > max_size:
                logger.error(f"文件过大: {file_size} bytes > {max_size} bytes")
                return False

            # 1. 上传文件到飞书
            request_body = CreateFileRequestBody.builder() \
                .file_type("doc") \
                .file_name(filename) \
                .file(file.read_bytes()) \
                .build()

            request = CreateFileRequest.builder() \
                .request_body(request_body) \
                .build()

            response = lark_http_client.im.v1.file.create(request)

            if not response.success():
                logger.error(f"文件上传失败: {response.msg}, code: {response.code}")
                return False

            file_key = response.data.file_key
            logger.info(f"文件上传成功: {filename}, file_key: {file_key}")

            # 2. 发送文件消息
            import lark_oapi as lark
            message_content = {"file_key": file_key}

            msg_body = CreateMessageRequestBody.builder() \
                .receive_id(chat_id) \
                .msg_type("file") \
                .content(lark.JSON.marshal(message_content)) \
                .build()

            msg_request = CreateMessageRequest.builder() \
                .request_body(msg_body) \
                .receive_id_type("chat_id") \
                .build()

            msg_response = lark_http_client.im.v1.message.create(msg_request)

            if msg_response.success():
                logger.info(f"文件发送成功: {filename}, chat_id: {chat_id}")
                return True
            else:
                logger.error(f"文件发送失败: {msg_response.msg}, code: {msg_response.code}")
                return False

        except Exception as e:
            logger.error(f"文件上传失败: {e}", exc_info=True)
            return False
```

#### 3.3.3 ContextExporter 服务

复用 SessionsService 的所有解析逻辑：

```python
# app/services/context_exporter.py

from enum import Enum
from app.services.sessions_service import sessions_service  # 复用现有服务
from app.services.file_uploader import file_uploader
from app.services.exporters.markdown_exporter import MarkdownExportFormatter
from app.services.exporters.json_exporter import JSONExportFormatter
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass
from typing import Optional
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

class ExportFormat(Enum):
    MARKDOWN = "markdown"
    JSON = "json"

@dataclass
class ExportOptions:
    """导出选项"""
    session_id: str
    format: ExportFormat = ExportFormat.MARKDOWN
    include_timestamps: bool = True
    include_tool_details: bool = True

@dataclass
class ExportContext:
    """导出上下文（解析后的会话数据）"""
    session_id: str
    cwd: str
    started_at: datetime
    title: str
    messages: list[RecentMessage]
    project_path: str
    file_size: int

class ContextExporter:
    """上下文导出服务 - 完全复用 SessionsService 解析逻辑"""

    def __init__(self):
        # 复用现有的 SessionsService 实例
        # 不需要 self.sessions_service = sessions_service

    async def get_session_context(self, session_id: str, file_path: str) -> Optional[ExportContext]:
        """获取会话上下文用于导出

        完全复用 SessionsService 的解析逻辑
        """
        # 复用现有的会话详情获取方法
        detail = await sessions_service.get_session_detail(session_id, file_path)
        if not detail:
            return None

        # 复用现有的历史消息获取方法
        messages = sessions_service.get_recent_messages(
            session_id, file_path, limit=1000  # 导出时获取更多消息
        )

        return ExportContext(
            session_id=session_id,
            cwd=detail.cwd if detail.cwd else detail.project_path,
            started_at=detail.modified_at,
            title=detail.title or "未命名会话",
            messages=messages,
            project_path=detail.project_path,
            file_size=detail.file_size,
        )

    async def export_and_send(
        self,
        chat_id: str,
        options: ExportOptions
    ) -> bool:
        """
        导出会话并发送文件给用户

        Returns:
            成功返回 True
        """
        try:
            # 获取会话上下文
            sessions = await sessions_service.get_sessions_list(chat_id)
            session_info = next(
                (s for s in sessions if s.session_id == options.session_id), None
            )
            if not session_info:
                logger.warning(f"未找到会话: {options.session_id}")
                return False

            context = await self.get_session_context(
                options.session_id, session_info.file_path
            )
            if not context:
                return False

            # 选择格式化器
            if options.format == ExportFormat.MARKDOWN:
                formatter = MarkdownExportFormatter()
            elif options.format == ExportFormat.JSON:
                formatter = JSONExportFormatter()
            else:
                logger.error(f"不支持的导出格式: {options.format}")
                return False

            # 格式化内容
            content = await formatter.format(context, options)

            # 生成文件名（根据格式动态获取扩展名）
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_ext = formatter.file_extension()
            filename = f"claude_conversation_{options.session_id[:12]}_{timestamp}.{file_ext}"

            # 保存到临时目录
            temp_dir = Path(settings.EXPORT_TEMP_DIR)
            temp_dir.mkdir(parents=True, exist_ok=True)
            file_path = temp_dir / filename

            file_path.write_text(content, encoding="utf-8")
            logger.info(f"导出文件已保存: {file_path}")

            # 上传文件并发送
            success = await file_uploader.upload_and_send_file(
                chat_id, str(file_path), filename
            )

            return success

        except Exception as e:
            logger.error(f"导出会话失败: {e}", exc_info=True)
            return False
```

#### 3.3.4 ExportFormatter 策略模式

```python
# app/services/exporters/base_exporter.py

from abc import ABC, abstractmethod
from app.services.context_exporter import ExportContext, ExportOptions

class BaseExportFormatter(ABC):
    """导出格式化器基类"""

    @abstractmethod
    async def format(self, context: ExportContext, options: ExportOptions) -> str:
        """格式化导出内容为字符串"""
        pass

    @abstractmethod
    def file_extension(self) -> str:
        """返回文件扩展名"""
        pass

# app/services/exporters/markdown_exporter.py

from .base_exporter import BaseExportFormatter
from app.services.sessions_service import sessions_service  # 复用现有格式化方法

class MarkdownExportFormatter(BaseExportFormatter):
    """Markdown 格式导出器"""

    async def format(self, context: ExportContext, options: ExportOptions) -> str:
        """生成 Markdown 格式的导出内容

        完全复用 sessions_service.format_messages_table 的逻辑
        """
        lines = []

        # 头部信息
        lines.append("# Claude Code 对话导出\n")
        lines.append(f"**会话 ID**: `{context.session_id}`\n")
        lines.append(f"**工作目录**: `{context.cwd}`\n")
        lines.append(f"**项目路径**: `{context.project_path}`\n")

        if options.include_timestamps:
            lines.append(f"**导出时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        lines.append("---\n\n")

        # 摘要
        lines.append("## 📋 执行摘要\n")
        lines.append(f"- 会话标题: {context.title}\n")
        lines.append(f"- 消息数量: {len(context.messages)}\n")
        lines.append(f"- 文件大小: {context.file_size / 1024:.2f} KB\n")
        lines.append("---\n\n")

        # 对话历史
        lines.append("## 💬 对话历史\n")
        if context.messages:
            lines.append(sessions_service.format_messages_table(context.messages))
        else:
            lines.append("暂无历史消息\n")

        return "\n".join(lines)

    def file_extension(self) -> str:
        return "md"

# app/services/exporters/json_exporter.py

from .base_exporter import BaseExportFormatter
import json

class JSONExportFormatter(BaseExportFormatter):
    """JSON 格式导出器"""

    async def format(self, context: ExportContext, options: ExportOptions) -> str:
        """生成 JSON 格式的导出内容"""

        # 转换消息为可序列化的字典
        messages_data = []
        for msg in context.messages:
            messages_data.append({
                "role": msg.role,
                "content": msg.content,
                "timestamp": msg.timestamp
            })

        export_data = {
            "metadata": {
                "session_id": context.session_id,
                "cwd": context.cwd,
                "project_path": context.project_path,
                "exported_at": datetime.now().isoformat(),
            },
            "session": {
                "title": context.title,
                "started_at": context.started_at.isoformat() if context.started_at else None,
                "message_count": len(context.messages),
                "file_size": context.file_size,
            },
            "messages": messages_data,
        }

        return json.dumps(export_data, ensure_ascii=False, indent=2)

    def file_extension(self) -> str:
        return "json"
```

#### 3.3.5 新增系统命令

```python
# app/services/system_command_strategies/export_command.py

from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
    SystemCommandContext,
    CommandResult,
)

class ExportCommandStrategy(BaseSystemCommandStrategy):
    """导出命令处理"""

    @property
    def command_name(self) -> str:
        return "/export"

    @property
    def description(self) -> str:
        return "导出当前会话（保存为 Markdown 文件并发送）"

    async def execute(self, context: SystemCommandContext) -> CommandResult:
        """
        使用示例：
        /export                    # 默认导出当前会话（Markdown）
        /export json               # 导出为 JSON
        /export session-abc123      # 导出指定会话
        """
        from app.services.context_exporter import context_exporter, ExportFormat
        from app.services.sessions_service import sessions_service
        from app.client.lark_http_api import send_text_message
        from app.utils.logger import get_logger

        logger = get_logger(__name__)

        try:
            # 解析参数
            args = context.args
            export_format = ExportFormat.MARKDOWN

            # 检查格式参数
            for arg in args:
                if arg.lower() == "json":
                    export_format = ExportFormat.JSON

            # 确定要导出的会话
            session_id = None

            # 检查是否指定了会话 ID
            for arg in args:
                if arg.startswith("session-"):
                    session_id = arg.replace("session-", "")

            # 如果没有指定会话 ID，从当前 chat_id 获取
            if not session_id:
                from app.client.claude_client import claude_client
                current_client = claude_client._clients.get(context.chat_id)
                if current_client and current_client.options.resume:
                    session_id = current_client.options.resume
                else:
                    # 从会话列表中获取最新的
                    sessions_list = await sessions_service.get_sessions_list(context.chat_id)
                    if sessions_list:
                        session_id = sessions_list[0].session_id

            if not session_id:
                send_text_message(context.chat_id, "❌ 未找到可导出的会话")
                return CommandResult(success=False, error="未找到可导出的会话")

            # 获取会话信息
            sessions = await sessions_service.get_sessions_list(context.chat_id)
            session_info = next(
                (s for s in sessions if s.session_id == session_id), None
            )
            if not session_info:
                send_text_message(context.chat_id, "❌ 会话不存在")
                return CommandResult(success=False, error="会话不存在")

            # 创建导出选项
            from app.services.context_exporter import ExportOptions
            options = ExportOptions(
                session_id=session_id,
                format=export_format,
                include_timestamps=True,
                include_tool_details=True,
            )

            # 执行导出并发送
            success = await context_exporter.export_and_send(context.chat_id, options)

            if success:
                return CommandResult(success=True, message="导出成功，文件将发送到飞书")
            else:
                send_text_message(context.chat_id, "❌ 导出失败")
                return CommandResult(success=False, error="导出失败")

        except Exception as e:
            logger.error(f"导出命令执行失败: {e}", exc_info=True)
            send_text_message(context.chat_id, "❌ 导出过程中出现错误")
            return CommandResult(success=False, error=str(e))
```

#### 3.3.6 导出内容结构

##### 3.6.1 Markdown 格式示例

```markdown
# Claude Code 对话导出

**会话 ID**: session-abc123
**工作目录**: /path/to/project
**项目路径**: /path/to/project
**导出时间**: 2025-01-24 10:30:00

---

## 📋 执行摘要

- 会话标题: 用户登录功能开发
- 消息数量: 15
- 文件大小: 125.50 KB

---

## 💬 对话历史

👤 用户 (10:15:00)
帮我写一个用户登录的 API 接口
---

🤖 Claude (10:15:30)
我来帮你创建用户登录 API。首先让我看看项目结构...
---

**工具调用**:
- `Glob("**/api/**/*.py")`
- `Read("app/api/auth.py")`
```

##### 3.6.2 JSON 格式示例

```json
{
  "metadata": {
    "session_id": "session-abc123",
    "cwd": "/path/to/project",
    "project_path": "/path/to/project",
    "exported_at": "2025-01-24T10:30:00Z"
  },
  "session": {
    "title": "用户登录功能开发",
    "started_at": "2025-01-24T10:00:00Z",
    "message_count": 15,
    "file_size": 128512
  },
  "messages": [
    {
      "timestamp": "2025-01-24T10:15:00Z",
      "role": "user",
      "content": "帮我写一个用户登录的 API 接口"
    },
    {
      "timestamp": "2025-01-24T10:15:30Z",
      "role": "assistant",
      "content": "我来帮你创建用户登录 API。首先让我看看项目结构..."
    }
  ]
}
```

### 3.4 用户交互流程

```
用户输入: /export
    │
    ▼
[获取当前会话] 获取 session_id
    │
    ▼
[解析会话文件] 复用 SessionsService._extract_session_info
    │
    ▼
[格式化 Markdown] MarkdownExportFormatter.format()
    │
    ▼
[保存到临时目录] settings.EXPORT_TEMP_DIR/*.md
    │
    ▼
[上传文件并发送] FileUploader.upload_and_send_file()
    │
    ▼
[发送结果消息] "导出成功，文件已发送到飞书"
```

### 3.5 文件存储和发送

```
临时目录结构：
~/.claude/exports/
├── claude_conversation_abc123_20250124_103045.md
└── ...
```

文件发送流程：
1. 导出生成 Markdown 文件
2. 保存到临时目录
3. 上传文件到飞书（获取 file_key）
4. 发送 msg_type="file" 消息给用户
5. 用户点击消息中的文件即可下载
```

## 4. 实现步骤

### 4.1 阶段一：核心功能

| 步骤 | 任务 | 说明 |
|------|------|------|
| 1 | 实现 `FileUploader` 服务 | 需要实现飞书文件上传 API |
| 2 | 实现 `ContextExporter` 服务 | 复用 SessionsService 解析逻辑 |
| 3 | 实现 `MarkdownExportFormatter` | 复用 format_messages_table |
| 4 | 实现 `JSONExportFormatter` | 生成 JSON 结构 |
| 5 | 实现 `ExportCommandStrategy` | `/export` 命令处理 |
| 6 | 注册 `/export` 命令 | 更新 SystemCommandRegistry |
| 7 | 添加导出配置项 | EXPORT_TEMP_DIR |
| 8 | 集成测试 | - |

### 4.2 阶段二：已整合

文件上传 API 已整合到 FileUploader 服务中，使用现有的 `lark_http_client`（基于 tenant_access_token），无需额外开发。

## 5. 依赖项

当前项目已有所需依赖，只需添加配置项：

```python
# app/config/settings.py

# 导出功能配置
EXPORT_ENABLED = os.getenv("EXPORT_ENABLED", "true").lower() == "true"
EXPORT_TEMP_DIR = os.path.expanduser(
    os.getenv("EXPORT_TEMP_DIR", "~/.claude/exports")
)
```

## 6. 风险与注意事项

### 6.1 飞书文件上传 API

| 问题 | 说明 |
|------|------|
| **使用 tenant_access_token** | 飞书文件上传使用租户访问令牌，复用现有的 `lark_http_client` |
| **文件大小限制** | 飞书限制单个文件最大 100MB |
| **文件类型限制** | 仅支持 doc/docx/pdf/excel/word 等类型，导出文件为 doc 类型 |

### 6.2 数据一致性

**设计保证**：
- ✅ 完全复用 `SessionsService` 的所有解析方法
- ✅ 导出内容与会话恢复时显示的内容完全一致
- ✅ 原重逻辑与会话列表一致

### 6.3 消息长度处理

- Markdown 文件不限制长度，文件消息不受限制
- 用户可以自由下载完整文件

## 7. 配置项

已在依赖项章节中定义，无需重复配置。

## 8. 测试计划

### 8.1 单元测试

```python
# tests/test_context_exporter.py

class TestContextExporter:
    async def test_get_session_context(self):
        """测试获取会话上下文（复用 SessionsService）"""

    async def test_export_markdown(self):
        """测试 Markdown 导出"""

    async def test_export_json(self):
        """测试 JSON 导出"""
```

### 8.2 集成测试

- 测试 `/export` 命令完整流程
- 测试复用 SessionsService 的正确性
- 测试文件发送功能

### 8.3 手动测试场景

| 场景 | 验证点 |
|------|----------|
| 当前会话导出 | 正确导出，文件内容完整 |
| 指定会话导出 | 正确导出指定会话 |
| 格式切换 | Markdown/JSON 格式都正常 |
| 空会话 | 返回友好错误消息 |
