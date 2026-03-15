"""
Memory 管理核心服务

职责:
1. 处理 Stop Hook 触发的记忆提取
2. 管理记忆的创建、更新、删除
3. 使用 ClaudeClient 进行记忆改进
4. 与 MemoryStorage 交互进行持久化
"""

import asyncio
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from claude_agent_sdk import ClaudeAgentOptions, query

from app.config import settings
from app.models.memory_models import (
    MemoryCategory,
    MemoryConfirmation,
    MemoryContent,
    MemoryEntry,
    MemoryExtractionContext,
    MemoryImportance,
    MemoryList,
    MemoryType,
    MemoryUpdateRequest,
)
from app.services.memory_confirmation_service import memory_confirmation_service
from app.services.notes_storage import memory_storage
from app.utils.logger import get_logger

logger = get_logger(__name__)


class NotesService:
    """Memory 管理核心服务"""

    def __init__(self):
        self.storage = memory_storage
        self._pending_confirmations: Dict[str, MemoryConfirmation] = {}
        self._extraction_locks: Dict[str, asyncio.Lock] = {}
        self._confirmation_timeout = 30 * 60  # 30分钟

    async def trigger_memory_extraction(
        self,
        session_id: str,
        transcript_path: str,
        cwd: str,
        chat_id: str,
        user_id: str,
    ) -> Dict[str, Any]:
        """
        Stop Hook 触发记忆提取 (异步)

        此方法被 Stop Hook 调用,应该快速返回,不阻塞会话结束。

        Args:
            session_id: 会话 ID
            transcript_path: 会话历史文件路径
            cwd: 工作目录
            chat_id: 飞书聊天 ID
            user_id: 飞书用户 ID

        Returns:
            Hook JSON Output
        """
        # 使用 async_ 模式,不阻塞会话结束
        # 创建后台任务处理记忆提取
        asyncio.create_task(
            self._extract_memory_async(
                session_id=session_id,
                transcript_path=transcript_path,
                cwd=cwd,
                chat_id=chat_id,
                user_id=user_id,
            )
        )

        return {"async_": True, "asyncTimeout": 3000000}  # 5分钟超时

    async def _extract_memory_async(
        self,
        session_id: str,
        transcript_path: str,
        cwd: str,
        chat_id: str,
        user_id: str,
    ) -> None:
        """异步执行记忆提取"""
        try:
            logger.info(
                f"开始异步记忆提取 - session: {session_id}, "
                f"user: {user_id}, chat: {chat_id}"
            )

            # 防止并发提取同一会话
            lock = self._extraction_locks.setdefault(session_id, asyncio.Lock())
            async with lock:
                # 1. 读取会话历史
                context = await self._build_extraction_context(
                    session_id, transcript_path, cwd, chat_id, user_id
                )

                # 2. 调用 Claude Code 生成候选记忆
                candidate_memories = await self._generate_candidate_memories(context)

                if not candidate_memories:
                    logger.info(f"会话 {session_id} 无需提取记忆")
                    return

                # 3. 创建确认请求
                confirmation = MemoryConfirmation(
                    confirmation_id=self._generate_confirmation_id(),
                    session_id=session_id,
                    user_id=user_id,
                    chat_id=chat_id,
                    cwd=cwd,
                    candidate_memories=candidate_memories,
                    created_at=datetime.now(),
                    expires_at=datetime.now()
                    + timedelta(seconds=self._confirmation_timeout),
                )

                self._pending_confirmations[confirmation.confirmation_id] = confirmation

                # 4. 发送确认卡片
                await memory_confirmation_service.send_confirmation_card(
                    confirmation=confirmation
                )

                logger.info(
                    f"记忆确认请求已发送 - confirmation: {confirmation.confirmation_id}, "
                    f"memories: {len(candidate_memories)}"
                )

        except Exception as e:
            logger.error(
                f"异步记忆提取失败 - session: {session_id}: {e}", exc_info=True
            )

    async def _build_extraction_context(
        self,
        session_id: str,
        transcript_path: str,
        cwd: str,
        chat_id: str,
        user_id: str,
    ) -> MemoryExtractionContext:
        """构建记忆提取上下文"""
        # 读取 JSONL 会话文件
        messages = []
        transcript_file = Path(transcript_path)

        if transcript_file.exists():
            with open(transcript_file, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        data = json.loads(line)
                        # 只提取有意义的对话内容
                        if data.get("type") in ("user", "assistant"):
                            messages.append(data)
                    except json.JSONDecodeError:
                        continue

        return MemoryExtractionContext(
            session_id=session_id,
            transcript_path=transcript_path,
            cwd=cwd,
            user_id=user_id,
            chat_id=chat_id,
            messages=messages[-50:],  # 最近50条消息
        )

    async def _generate_candidate_memories(
        self, context: MemoryExtractionContext
    ) -> List[MemoryEntry]:
        """
        使用 Claude API 生成候选记忆

        将会话历史发送给 Claude,请求其提取关键信息并结构化为记忆
        """
        extraction_prompt = self._build_extraction_prompt(context)

        memories_data = []

        try:
            async for message in query(
                prompt=extraction_prompt,
                options=ClaudeAgentOptions(
                    output_format={
                        "type": "json_schema",
                        "schema": MemoryList.model_json_schema(),
                    }
                ),
            ):
                if hasattr(message, "structured_output"):
                    # Validate and get fully typed result
                    memories_data = MemoryList.model_validate(message.structured_output)

        except Exception as e:
            logger.error(f"Claude 记忆提取失败: {e}", exc_info=True)

        # 转换为 MemoryEntry 对象
        memories = []
        for mem_data in memories_data.memories:
            try:
                # 确定 memory_type
                category = mem_data.category
                if category == "user_preference":
                    memory_type = MemoryType.USER
                else:
                    memory_type = MemoryType.PROJECT

                memory = MemoryEntry(
                    memory_type=memory_type,
                    category=MemoryCategory(category),
                    title=mem_data.title or "未命名记忆",
                    content=mem_data.content or "",
                    tags=mem_data.tags or [],
                    importance=MemoryImportance(mem_data.importance or "medium"),
                    created_by=context.user_id,
                    session_id=context.session_id,
                    project_path=(
                        context.cwd if memory_type == MemoryType.PROJECT else None
                    ),
                )
                memories.append(memory)
            except Exception as e:
                logger.warning(f"解析记忆数据失败: {e}, data: {mem_data}")
                continue

        return memories

    def _build_extraction_prompt(self, context: MemoryExtractionContext) -> str:
        """构建记忆提取提示词"""
        conversation_summary = self._summarize_conversation(context.messages)

        return settings.MEMORY_EXTRACTION_PROMPT.format(
            conversation_summary=conversation_summary,
            cwd=context.cwd,
        )

    def _summarize_conversation(self, messages: List[Dict]) -> str:
        """总结对话内容"""
        summary_parts = []
        for msg in messages[-20:]:  # 最近20条
            msg_type = msg.get("type")
            if msg_type == "user":
                content = msg.get("message", "")
                if isinstance(content, dict):
                    content = content.get("content", str(content))
                elif isinstance(content, list):
                    texts = [
                        c.get("text", "") for c in content if c.get("type") == "text"
                    ]
                    content = " ".join(texts)
                summary_parts.append(f"用户: {str(content)[:100]}")
            elif msg_type == "assistant":
                # 简化处理 assistant 消息
                pass
        return "\n".join(summary_parts)

    def _generate_confirmation_id(self) -> str:
        """生成确认 ID"""
        import uuid

        return f"mem_{uuid.uuid4().hex[:12]}"

    async def confirm_memory(
        self,
        confirmation_id: str,
        user_id: str,
        approved_indices: Optional[List[int]] = None,
        modifications: Optional[Dict[int, str]] = None,
    ) -> Dict[str, Any]:
        """
        处理用户确认记忆

        Args:
            confirmation_id: 确认 ID
            user_id: 用户 ID
            approved_indices: 批准的记忆索引列表 (None 表示全部批准)
            modifications: 索引到修改后内容的映射

        Returns:
            处理结果
        """
        confirmation = self._pending_confirmations.get(confirmation_id)
        if not confirmation:
            raise ValueError(f"确认请求不存在: {confirmation_id}")

        if confirmation.user_id != user_id:
            raise ValueError("用户不匹配")

        # 处理批准的记忆
        saved_count = 0
        if approved_indices is None:
            # 全部批准
            approved_indices = list(range(len(confirmation.candidate_memories)))

        for idx in approved_indices:
            if idx < len(confirmation.candidate_memories):
                memory = confirmation.candidate_memories[idx]

                # 应用修改
                if modifications and idx in modifications:
                    memory.content = modifications[idx]

                # 保存记忆
                await self.storage.save_memory(
                    user_id=user_id,
                    memory_type=memory.memory_type,
                    memory=memory,
                    context={
                        "session_id": confirmation.session_id,
                        "cwd": confirmation.cwd,
                    },
                )
                saved_count += 1

        # 清理确认请求
        del self._pending_confirmations[confirmation_id]

        logger.info(
            f"记忆确认完成 - confirmation: {confirmation_id}, " f"saved: {saved_count}"
        )

        return {"success": True, "saved_count": saved_count}

    async def cancel_confirmation(self, confirmation_id: str, user_id: str) -> None:
        """取消确认请求 (用户拒绝)"""
        if confirmation_id in self._pending_confirmations:
            confirmation = self._pending_confirmations[confirmation_id]
            del self._pending_confirmations[confirmation_id]
            logger.info(f"记忆确认已取消 - confirmation: {confirmation_id}")

    async def list_memories(
        self,
        user_id: str,
        memory_type: Optional[MemoryType] = None,
        project_path: Optional[str] = None,
        tags: Optional[List[str]] = None,
        limit: int = 50,
    ) -> List[MemoryEntry]:
        """列出记忆"""
        return await self.storage.list_memories(
            user_id=user_id,
            memory_type=memory_type,
            project_path=project_path,
            tags=tags,
            limit=limit,
        )

    async def delete_memory(self, user_id: str, memory_id: str) -> bool:
        """删除记忆"""
        return await self.storage.delete_memory(user_id, memory_id)

    async def update_memory(
        self, user_id: str, memory_id: str, update_request: MemoryUpdateRequest
    ) -> Optional[MemoryEntry]:
        """更新记忆"""
        return await self.storage.update_memory(user_id, memory_id, update_request)

    async def improve_memory_with_claude(
        self, chat_id: str, user_id: str, memory_id: str, improvement_prompt: str
    ) -> Optional[MemoryEntry]:
        """
        使用 ClaudeClient 改进记忆

        这是用户请求的功能,让 Claude 帮助优化记忆内容
        """
        # 注意: 这里暂时不实现,因为需要导入 ClaudeClient,会造成循环依赖
        # 将在后续集成时实现
        logger.warning(f"记忆改进功能暂未实现 - memory_id: {memory_id}")
        return None


# 全局服务实例
notes_service = NotesService()
