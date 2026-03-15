"""
Memory 确认服务

处理记忆提取的用户确认流程
"""

from typing import Any, Dict

from app.client.lark_http_api import send_interactive_card
from app.models.memory_models import MemoryConfirmation
from app.utils.logger import get_logger

logger = get_logger(__name__)


class MemoryConfirmationService:
    """Memory 确认服务"""

    async def send_confirmation_card(self, confirmation: MemoryConfirmation) -> None:
        """发送记忆确认卡片到飞书"""
        try:
            card_content = self._build_confirmation_card(confirmation)
            send_interactive_card(confirmation.chat_id, card_content)
            logger.info(
                f"记忆确认卡片已发送 - confirmation: {confirmation.confirmation_id}"
            )
        except Exception as e:
            logger.error(f"发送记忆确认卡片失败: {e}", exc_info=True)

    def _build_confirmation_card(
        self, confirmation: MemoryConfirmation
    ) -> Dict[str, Any]:
        """构建记忆确认卡片"""
        elements = []

        # 添加头部说明
        elements.append(
            {
                "tag": "markdown",
                "content": f"<at id={confirmation.user_id}></at> "
                "**会话记忆提取完成**\n"
                f"从会话中提取了 **{len(confirmation.candidate_memories)}** 条候选记忆，请确认是否保存。",
            }
        )

        elements.append({"tag": "hr"})

        # 为每个记忆添加展示区域
        for idx, memory in enumerate(confirmation.candidate_memories):
            # 记忆卡片
            memory_elements = self._build_memory_element(confirmation, idx, memory)
            elements.extend(memory_elements)

            if idx < len(confirmation.candidate_memories) - 1:
                elements.append({"tag": "hr"})

        # 添加操作按钮
        actions = [
            {
                "tag": "button",
                "text": {"tag": "plain_text", "content": "✅ 全部批准"},
                "type": "primary",
                "value": {
                    "action": "confirm_memory_all",
                    "confirmation_id": confirmation.confirmation_id,
                    "user_id": confirmation.user_id,
                },
            },
            {
                "tag": "button",
                "text": {"tag": "plain_text", "content": "🚫 全部拒绝"},
                "type": "danger",
                "value": {
                    "action": "reject_memory_all",
                    "confirmation_id": confirmation.confirmation_id,
                    "user_id": confirmation.user_id,
                },
            },
        ]

        elements.append({"tag": "action", "actions": actions})

        return {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {
                    "tag": "plain_text",
                    "content": f"📝 记忆确认 ({len(confirmation.candidate_memories)} 条)",
                },
                "template": "blue",
            },
            "elements": elements,
        }

    def _build_memory_element(
        self, confirmation: MemoryConfirmation, idx: int, memory: "MemoryEntry"
    ) -> list[Dict[str, Any]]:
        """构建单个记忆的展示元素"""
        elements = []

        # 类型标签颜色映射
        type_colors = {
            "project_convention": "grey",
            "important_conclusion": "orange",
            "user_preference": "green",
            "context_info": "blue",
        }
        color = type_colors.get(memory.category.value, "grey")

        # 类型标签
        type_label = memory.category.value.replace("_", " ").title()

        # 内容展示
        content_preview = memory.content[:200]
        if len(memory.content) > 200:
            content_preview += "..."

        # 记忆类型标签
        memory_type_emoji = (
            "👤 **用户**" if memory.memory_type.value == "user" else "📁 *项目*"
        )

        elements.append(
            {
                "tag": "div",
                "text": {
                    "tag": "lark_md",
                    "content": f"**{idx + 1}. [{memory_type_emoji}] [{type_label}] {memory.title}**\n"
                    f"{content_preview}",
                },
            }
        )

        # 标签展示
        if memory.tags:
            tags_str = "、".join(f"*{tag}*" for tag in memory.tags[:5])
            elements.append(
                {
                    "tag": "div",
                    "text": {"tag": "lark_md", "content": f"**标签**: {tags_str}"},
                }
            )

        # 操作按钮（单个记忆）
        elements.append(
            {
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "✓ 批准"},
                        "type": "default",
                        "value": {
                            "action": "confirm_memory_single",
                            "confirmation_id": confirmation.confirmation_id,
                            "memory_index": idx,
                        },
                    },
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "忽略"},
                        "type": "default",
                        "value": {
                            "action": "reject_memory_single",
                            "confirmation_id": confirmation.confirmation_id,
                            "memory_index": idx,
                        },
                    },
                ],
            }
        )

        return elements


# 全局实例
memory_confirmation_service = MemoryConfirmationService()
