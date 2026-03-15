"""MCP command strategy - Display MCP server configurations."""

import json
from typing import Any

from app.client.lark_http_api import send_text_message
from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
    CommandResult,
    SystemCommandContext,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


class McpCommandStrategy(BaseSystemCommandStrategy):
    """Strategy for handling /mcp command."""

    @property
    def command_name(self) -> str:
        return "/mcp"

    @property
    def description(self) -> str:
        return "查看 MCP 服务器配置"

    async def execute(self, context: SystemCommandContext) -> CommandResult:
        """Execute the mcp command."""
        try:
            # Claude Code SDK 的 MCP servers 属于底层运行时配置，目前 AgentClient facade/session 不暴露。
            # 为了彻底退役 claude_client，这里暂时只返回提示信息。
            send_text_message(
                context.chat_id,
                "⚠️ 当前实现已移除 claude_client 依赖，暂无法从运行时读取 MCP servers。\n"
                "如需查看/修改 MCP 配置，请在工作目录中检查 `.mcp.json` 文件。",
                markdown=True,
            )
            return CommandResult(success=True, message="MCP servers not available")

            # 格式化输出详细信息
            result = self._format_mcp_servers(mcp_servers)

            # 发送消息到飞书
            send_text_message(context.chat_id, result, markdown=True)

            logger.info(
                f"MCP 命令执行成功 - chat_id: {context.chat_id}, "
                f"servers: {len(mcp_servers)}"
            )
            return CommandResult(
                success=True,
                message=f"Displayed {len(mcp_servers)} MCP servers",
                data={"server_count": len(mcp_servers)},
            )

        except Exception as e:
            logger.error(f"处理 /mcp 命令失败: {e}", exc_info=True)
            send_text_message(context.chat_id, f"❌ 命令执行失败: {str(e)}")
            return CommandResult(success=False, error=str(e))

    def _format_mcp_servers(self, mcp_servers: dict[str, Any]) -> str:
        """格式化 MCP 服务器配置为 Markdown."""
        lines = [f"**🔌 MCP 服务器列表 (共 {len(mcp_servers)} 个)**\n"]

        if len(mcp_servers) == 0:
            lines.append("❌ 当前未加载任何 MCP 服务器\n")
            lines.append("💡 提示：在工作目录下创建 `.mcp.json` 文件来配置 MCP 服务器")
            lines.append("mcp 配置文件示意：")
            lines.append(
                """{
    "mcpServers": {
        "feishu-mcp": {
            "url": "https://mcp.larkoffice.com/mcp/mcp_xxx",
            "type": "http"
        }
    }
}
"""
            )
            return "\n".join(lines)

        for name, config in mcp_servers.items():
            lines.append(f"### {name}")
            lines.append(f"• 类型: {config.get('type', 'unknown')}")

            server_type = config.get("type", "")

            if server_type == "stdio":
                # stdio 类型服务器
                command = config.get("command", "N/A")
                lines.append(f"• 命令: {command}")

                args = config.get("args")
                if args:
                    args_str = json.dumps(args, ensure_ascii=False)
                    lines.append(f"• 参数: {args_str}")

                env = config.get("env")
                if env:
                    env_str = json.dumps(env, ensure_ascii=False)
                    lines.append(f"• 环境变量: {env_str}")

            elif server_type in ["sse", "http"]:
                # SSE/HTTP 类型服务器
                url = config.get("url", "N/A")
                lines.append(f"• URL: {url}")

                headers = config.get("headers")
                if headers:
                    headers_str = json.dumps(headers, ensure_ascii=False)
                    lines.append(f"• Headers: {headers_str}")

            elif server_type == "sdk":
                # SDK 类型服务器
                lines.append("• 实例: SDK 内置服务器")

            # 自动生成描述
            description = self._generate_description(name, config)
            lines.append(f"• 描述: {description}")
            lines.append("")  # 空行分隔

        return "\n".join(lines)

    def _generate_description(self, name: str, config: dict[str, Any]) -> str:
        """根据服务器名称或配置生成描述."""
        type_ = config.get("type", "")

        # stdio 类型常见服务器识别
        if type_ == "stdio":
            command = config.get("command", "")
            args = config.get("args", [])

            # 根据 args 中的包名识别
            args_str = " ".join(str(arg) for arg in args)

            if "@modelcontextprotocol/server-filesystem" in args_str:
                return "本地文件系统访问"
            elif "@modelcontextprotocol/server-git" in args_str:
                return "Git 版本控制"
            elif "@modelcontextprotocol/server-postgres" in args_str:
                return "PostgreSQL 数据库访问"
            elif "@modelcontextprotocol/server-brave-search" in args_str:
                return "Brave 搜索引擎"
            elif "@modelcontextprotocol/server-fetch" in args_str:
                return "HTTP 请求与网页抓取"
            elif "@modelcontextprotocol/server-github" in args_str:
                return "GitHub API 集成"
            elif "@modelcontextprotocol/server-puppeteer" in args_str:
                return "浏览器自动化与截图"
            elif "@modelcontextprotocol/server-sqlite" in args_str:
                return "SQLite 数据库访问"

            # 根据名称推断
            name_lower = name.lower()
            if "filesystem" in name_lower or "fs" in name_lower:
                return "文件系统操作"
            elif "git" in name_lower:
                return "Git 版本控制"
            elif (
                "postgres" in name_lower
                or "database" in name_lower
                or "db" in name_lower
            ):
                return "数据库访问"
            elif "search" in name_lower:
                return "搜索功能"
            elif "fetch" in name_lower or "http" in name_lower:
                return "数据获取"
            elif "github" in name_lower:
                return "GitHub 集成"
            elif "browser" in name_lower or "puppeteer" in name_lower:
                return "浏览器操作"
            elif "sqlite" in name_lower:
                return "SQLite 数据库"

        # SSE/HTTP 类型
        elif type_ in ["sse", "http"]:
            return "远程 API 服务"

        # SDK 类型
        elif type_ == "sdk":
            return "SDK 内置服务"

        return "自定义服务器"
