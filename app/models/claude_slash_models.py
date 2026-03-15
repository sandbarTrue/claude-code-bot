"""Claude Code SDK Slash Commands 数据模型."""

from typing import List, Optional

from pydantic import BaseModel, Field


class ClaudeSlashCommand(BaseModel):
    """Claude Code SDK 内置的 slash command"""

    command: str = Field(..., description="命令名称，如 '/compact'")
    description: Optional[str] = Field(None, description="命令描述")

    class Config:
        """Pydantic 配置"""

        json_schema_extra = {
            "example": {
                "command": "/compact",
                "description": "Compact conversation history",
            }
        }


class SlashCommandsCache(BaseModel):
    """Slash commands 缓存数据"""

    commands: List[ClaudeSlashCommand] = Field(
        default_factory=list, description="命令列表"
    )
    discovered_at: Optional[float] = Field(None, description="发现时间戳")

    class Config:
        """Pydantic 配置"""

        json_schema_extra = {
            "example": {
                "commands": [
                    {"command": "/compact"},
                    {"command": "/clear"},
                    {"command": "/help"},
                ],
                "discovered_at": 1736761600.0,
            }
        }
