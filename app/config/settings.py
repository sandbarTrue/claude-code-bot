import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
# Load environment variables
load_dotenv(BASE_DIR / "../.env")

# Claude Code Agent Configuration
ANTHROPIC_BASE_URL = os.getenv("ANTHROPIC_BASE_URL", "http://127.0.0.1:3456")
ANTHROPIC_AUTH_TOKEN = os.getenv("ANTHROPIC_AUTH_TOKEN", "sk-12345")

# Feishu Configuration
FEISHU_APP_ID = os.getenv("FEISHU_APP_ID")
FEISHU_APP_SECRET = os.getenv("FEISHU_APP_SECRET")

# Application Configuration
APP_NAME = "Lark Code Bot"
APP_VERSION = "1.0.0"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Claude Agent Configuration
CLAUDE_AGENT_CWD = os.getenv("CLAUDE_AGENT_CWD", "./workspace")
CLAUDE_AGENT_PERMISSION_MODE = os.getenv("CLAUDE_AGENT_PERMISSION_MODE", "plan")

# Claude Agent Model Configuration
# Supported values: "opus", "sonnet", "haiku" (short aliases)
# Or full model names: "claude-opus-4-1-20250805", "claude-sonnet-4-5", etc.
# If not set, Claude Code will use its default model (usually sonnet)
CLAUDE_AGENT_MODEL = os.getenv("CLAUDE_AGENT_MODEL")  # Default: None (use SDK default)
CLAUDE_AGENT_FALLBACK_MODEL = os.getenv(
    "CLAUDE_AGENT_FALLBACK_MODEL"
)  # Optional fallback model

# Message Configuration
MAX_MESSAGE_LENGTH = int(os.getenv("MAX_MESSAGE_LENGTH", "4000"))
ENABLE_MESSAGE_SPLIT = os.getenv("ENABLE_MESSAGE_SPLIT", "true").lower() == "true"

# Message Split Configuration
MESSAGE_SPLIT_DELAY = float(
    os.getenv("MESSAGE_SPLIT_DELAY", "0.2")
)  # 分条消息发送间隔（秒）
MESSAGE_SPLIT_HEADER = (
    os.getenv("MESSAGE_SPLIT_HEADER", "true").lower() == "true"
)  # 是否为分条消息添加头部信息
MESSAGE_SPLIT_FOOTER = (
    os.getenv("MESSAGE_SPLIT_FOOTER", "true").lower() == "true"
)  # 是否为分条消息添加尾部信息
MAX_MESSAGE_CHUNKS = int(
    os.getenv("MAX_MESSAGE_CHUNKS", "3")
)  # 消息切片最大数量限制，超过则省略部分内容

# Tool Output Truncation Configuration
TOOL_OUTPUT_SHORT_MAX = int(
    os.getenv("TOOL_OUTPUT_SHORT_MAX", "500")
)  # 短内容最大长度（完整显示）
TOOL_OUTPUT_MEDIUM_MAX = int(
    os.getenv("TOOL_OUTPUT_MEDIUM_MAX", "1500")
)  # 中等内容最大长度
TOOL_OUTPUT_LONG_MAX = int(
    os.getenv("TOOL_OUTPUT_LONG_MAX", "3000")
)  # 长内容最大长度（严格截断）
TOOL_OUTPUT_TRUNCATE_ENABLED = (
    os.getenv("TOOL_OUTPUT_TRUNCATE_ENABLED", "true").lower() == "true"
)  # 是否启用工具输出截断

# User Access Control
# 用户白名单配置，多个用户ID用逗号分隔，例如: "ou_123,ou_456"
# 留空表示不限制（当 ENABLE_USER_WHITELIST=false 时）
ALLOWED_USERS = os.getenv("ALLOWED_USERS", "").split(",")
ALLOWED_USERS = [user.strip() for user in ALLOWED_USERS if user.strip()]  # 清理空白字符

# 是否启用用户白名单验证
ENABLE_USER_WHITELIST = os.getenv("ENABLE_USER_WHITELIST", "true").lower() == "true"

# 用户缓存配置
USER_CACHE_TTL = int(
    os.getenv("USER_CACHE_TTL", "3600")
)  # 用户缓存过期时间（秒），默认1小时
USER_CACHE_MAX_SIZE = int(
    os.getenv("USER_CACHE_MAX_SIZE", "1000")
)  # 用户缓存最大数量，默认1000个

# 群聊处理配置
GROUP_CHAT_CONFIG = {
    "only_reply_when_mentioned": os.getenv(
        "GROUP_ONLY_REPLY_WHEN_MENTIONED", "true"
    ).lower()
    == "true",  # 群聊只响应艾特机器人的消息
    "ignore_group_messages": os.getenv("GROUP_IGNORE_ALL_MESSAGES", "false").lower()
    == "true",  # 是否完全忽略群消息（优先级最高）
    "log_ignored_messages": os.getenv("GROUP_LOG_IGNORED_MESSAGES", "true").lower()
    == "true",  # 是否记录被忽略的消息
    "hide_tool_execution_in_group": os.getenv(
        "GROUP_HIDE_TOOL_EXECUTION", "true"
    ).lower()
    == "true",  # 群聊中是否隐藏工具执行消息，只显示结果
}

# 可配置的工作目录列表
AVAILABLE_DIRECTORIES = (
    os.getenv("AVAILABLE_DIRECTORIES", "./workspace").split(",")
    if os.getenv("AVAILABLE_DIRECTORIES", "./workspace")
    else []
)
AVAILABLE_DIRECTORIES = [
    path.strip() for path in AVAILABLE_DIRECTORIES if path.strip()
]  # 清理空白字符

# Add Directories Configuration
ADD_DIRS_ENABLED = os.getenv("ADD_DIRS_ENABLED", "true").lower() == "true"
MAX_ADD_DIRS = int(os.getenv("MAX_ADD_DIRS", "10"))

# Directory Browsing Configuration
MAX_BROWSE_DEPTH = int(os.getenv("MAX_BROWSE_DEPTH", "5"))  # 最大浏览深度
MAX_SUBDIRS_PER_PAGE = int(
    os.getenv("MAX_SUBDIRS_PER_PAGE", "30")
)  # 每页显示的子目录数量

# Sessions Management Configuration
SESSIONS_ENABLED = os.getenv("SESSIONS_ENABLED", "true").lower() == "true"
CLAUDE_PROJECTS_DIR = os.path.expanduser(
    os.getenv("CLAUDE_PROJECTS_DIR", "~/.claude/projects")
)
MAX_SESSIONS_DISPLAY = int(os.getenv("MAX_SESSIONS_DISPLAY", "20"))  # 最多显示的会话数
SESSIONS_CACHE_TTL = int(
    os.getenv("SESSIONS_CACHE_TTL", "300")
)  # 会话列表缓存时间（秒）
SESSIONS_PAGE_SIZE = int(os.getenv("SESSIONS_PAGE_SIZE", "5"))  # 每页显示的会话数

# Export Configuration
EXPORT_ENABLED = os.getenv("EXPORT_ENABLED", "true").lower() == "true"
EXPORT_TEMP_DIR = os.path.expanduser(
    os.getenv("EXPORT_TEMP_DIR", "~/.claude/exports")
)

# Claude CLI Path Configuration
# 指定 Claude CLI 可执行文件路径（可选）
# 如果不设置，SDK 将使用系统默认的 claude 命令
CLAUDE_CLI_PATH = os.getenv("CLAUDE_CLI_PATH")  # 默认为 None

# Tool Output Filter Configuration
# 工具输出过滤配置：根据工具名称控制是否完整显示工具执行过程
TOOL_OUTPUT_FILTER_CONFIG: dict[str, bool | list[str] | str | int] = {
    "enabled": os.getenv("TOOL_OUTPUT_FILTER_ENABLED", "true").lower() == "true",
    "filtered_tools": (
        os.getenv("TOOL_OUTPUT_FILTERED_TOOLS", "ExitPlanMode").split(",")
        if os.getenv("TOOL_OUTPUT_FILTERED_TOOLS")
        else ["ExitPlanMode"]
    ),
    "filter_mode": os.getenv(
        "TOOL_OUTPUT_FILTER_MODE", "simplified"
    ),  # silent/simplified
    "simplified_max_length": int(os.getenv("TOOL_OUTPUT_SIMPLIFIED_MAX_LENGTH", "100")),
}
# 清理工具名称列表中的空白字符
filtered_tools_raw = list(TOOL_OUTPUT_FILTER_CONFIG["filtered_tools"])
TOOL_OUTPUT_FILTER_CONFIG["filtered_tools"] = [
    tool.strip()
    for tool in filtered_tools_raw
    if isinstance(tool, str) and tool.strip()
]

# Memory Management Configuration
MEMORY_EXTRACTION_ENABLED = (
    os.getenv("MEMORY_EXTRACTION_ENABLED", "false").lower() == "true"
)


MEMORY_EXTRACTION_PROMPT = os.getenv(
    "MEMORY_EXTRACTION_PROMPT",
    """请分析以下对话,提取值得长期保存的信息作为记忆。

工作目录: {cwd}
会话摘要:
{conversation_summary}

请提取以下类型的记忆:
1. **项目约定**: 编码规范、架构决策、设计模式使用
2. **重要结论**: 技术选型理由、问题解决方案
3. **用户偏好**: 用户的编程习惯、常用工具、代码风格偏好
4. **上下文信息**: 项目结构、关键模块说明

返回 JSON 格式:
[
  {{
    "category": "project_convention|important_conclusion|user_preference|context_info",
    "title": "简短标题",
    "content": "详细内容",
    "tags": ["tag1", "tag2"],
    "importance": "high|medium|low"
  }}
]

只提取真正有价值的信息,不要创建过多记忆。如果没有值得保存的内容,返回空数组。""",
)

COMMON_MCP_PATH = os.getenv("COMMON_MCP_PATH")
