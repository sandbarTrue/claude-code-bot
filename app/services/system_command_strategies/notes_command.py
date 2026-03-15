"""
Memory 管理系统命令
"""

from app.client.lark_http_api import send_text_message
from app.models.memory_models import MemoryType
from app.services.notes_service import notes_service
from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
    CommandResult,
    SystemCommandContext,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


class NotesCommandStrategy(BaseSystemCommandStrategy):
    """Memory 管理命令策略 - /memory"""

    @property
    def command_name(self) -> str:
        return "/notes"

    @property
    def description(self) -> str:
        return "管理查看"

    async def execute(self, context: SystemCommandContext) -> CommandResult:
        try:
            if not context.args:
                result = await self._list_notes(context)
                result.message += "\n*/notes delete* 命令可以手动删除笔记"
                return result

            sub_command = context.args[0].lower()

            if sub_command == "list":
                return await self._list_notes(context)
            elif sub_command == "delete":
                return await self._delete_note(context)
            else:
                result = await self._list_notes(context)
                result.message += "\n*/notes delete* 命令可以手动删除笔记"
                return result
        except Exception as e:
            logger.error(f"Memory 命令执行失败: {e}", exc_info=True)
            return CommandResult(
                success=False, error=str(e), message=f"❌ 命令执行失败: {str(e)}"
            )

    async def _list_notes(self, context: SystemCommandContext) -> CommandResult:
        """列出记忆 (区分 user/project)"""
        try:
            memories = await notes_service.list_memories(
                user_id=context.user_id, limit=50
            )

            if not memories:
                send_text_message(context.chat_id, "暂无记忆")
                return CommandResult(success=True, message="No memories found")

            # 格式化输出,区分 user/project 类型
            lines = [f"**📝 记忆列表 (共 {len(memories)} 条)**\n"]
            for memory in memories:
                memory_type = (
                    "👤 用户" if memory.memory_type == MemoryType.USER else "📁 项目"
                )
                lines.append(f"- [{memory_type}] **{memory.title}**")
                lines.append(f"  {memory.content[:100]}...")
                if memory.tags:
                    tags_str = " ".join(f"`{tag}`" for tag in memory.tags[:3])
                    lines.append(f"  标签: {tags_str}")

            send_text_message(context.chat_id, "\n".join(lines), markdown=True)
            return CommandResult(
                success=True, message=f"Listed {len(memories)} memories"
            )

        except Exception as e:
            logger.error(f"列出记忆失败: {e}", exc_info=True)
            return CommandResult(success=False, message=f"❌ 列出记忆失败: {str(e)}")

    async def _delete_note(self, context: SystemCommandContext) -> CommandResult:
        """删除记忆"""
        try:
            if len(context.args) < 2:
                return CommandResult(
                    success=False, message="❌ 用法: /memory delete <memory_id>"
                )

            memory_id = context.args[1]
            success = await notes_service.delete_memory(
                user_id=context.user_id, memory_id=memory_id
            )

            if success:
                send_text_message(context.chat_id, f"✅ 已删除记忆: {memory_id}")
                return CommandResult(success=True, message="Memory deleted")
            else:
                return CommandResult(success=False, message=f"❌ 删除失败: {memory_id}")

        except Exception as e:
            logger.error(f"删除记忆失败: {e}", exc_info=True)
            return CommandResult(success=False, message=f"❌ 删除记忆失败: {str(e)}")
