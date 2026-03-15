"""会话管理服务"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from app.client.lark_http_api import send_interactive_card, send_text_message
from app.config import settings
from app.models.session_models import (
    ClaudeSessionInfo,
    RecentMessage,
    SessionDetailInfo,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


class SessionsService:
    """会话管理服务"""

    # UUID 格式正则：8-4-4-4-12 格式的十六进制数字
    UUID_PATTERN = re.compile(
        r"^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}\.jsonl$",
        re.IGNORECASE,
    )
    CACHE_TTL = settings.SESSIONS_CACHE_TTL  # 缓存有效期（秒）

    def __init__(self) -> None:
        self.claude_projects_dir = Path(settings.CLAUDE_PROJECTS_DIR).expanduser()
        self.max_sessions = settings.MAX_SESSIONS_DISPLAY
        self._cache: Optional[tuple[List[ClaudeSessionInfo], datetime]] = None

    def _decode_project_path(self, encoded_path: str) -> str:
        """解码项目目录名称为实际路径"""
        if not encoded_path.startswith("-"):
            return encoded_path

        path = encoded_path.lstrip("-")

        # Windows 路径检测
        if len(path) >= 2 and path[1] == "-" and path[0].isalpha():
            drive = path[0]
            rest = path[2:].replace("-", "/")
            return f"{drive}:/{rest}"

        return "/" + path.replace("-", "/")

    def _is_main_session_file(self, filename: str) -> bool:
        """判断是否为主会话文件"""
        return bool(self.UUID_PATTERN.match(filename))

    def _extract_session_info(
        self, session_file: Path
    ) -> tuple[Optional[str], str, str, Optional[str], Optional[datetime], bool]:
        """从 JSONL 文件中提取会话信息和用户消息

        Returns:
            (title, first_user_message, last_user_message, cwd, last_message_time, is_valid) 元组
            - title: 会话标题
            - first_user_message: 第一条实质性用户消息（非 Warmup/tool_result）
            - last_user_message: 最后一条用户消息
            - cwd: 工作目录（从文件中读取）
            - last_message_time: 最后一条消息的时间戳
            - is_valid: 会话是否有效（True=有效，False=无效应过滤）
        """
        title = None
        first_user_message = "无消息"
        last_user_message = "无消息"
        cwd = None
        last_message_time = None
        is_valid = True  # 默认有效

        try:
            # 检查文件是否为空
            if session_file.stat().st_size == 0:
                return None, "空会话", "空会话", None, None, False

            has_meaningful_content = False  # 是否有实质性内容（非 Warmup/tool_result）
            first_message_set = False  # 第一条实质性消息是否已设置

            with open(session_file, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        data = json.loads(line)

                        # 读取 cwd 字段（使用第一个遇到的 cwd）
                        if cwd is None:
                            cwd = data.get("cwd")
                            if cwd:
                                cwd = str(cwd)

                        if data.get("type") == "summary" and title is None:
                            title = data.get("summary", "").strip()
                            if len(title) > 100:
                                title = title[:97] + "..."

                        if data.get("type") == "user":
                            # 跳过元数据消息（如 Caveat 消息）
                            if data.get("isMeta"):
                                continue

                            msg_content = data.get("message", {})
                            if isinstance(msg_content, dict):
                                content = msg_content.get("content", "")
                            else:
                                content = str(msg_content)

                            if isinstance(content, str):
                                # 定义需要过滤的无意义命令
                                filtered_commands = (
                                    "warmup",
                                    "<command-name>/clear",
                                    "<command-name>/exit",
                                    "<local-command-stdout>",
                                )

                                # 只处理实质性内容（过滤无意义命令）
                                # 使用 contains 检查内容中是否包含这些命令
                                content_lower = content.lower()
                                is_filtered = any(
                                    cmd in content_lower for cmd in filtered_commands
                                )

                                content = content.strip()
                                if len(content) > 50:
                                    content = content[:47] + "..."

                                if len(content) > 1 and not is_filtered:
                                    # 设置第一条实质性消息（只设置一次）
                                    if not first_message_set:
                                        first_user_message = content
                                        first_message_set = True

                                    # 更新最后一条消息
                                    last_user_message = content

                                    # 标记有实质性内容
                                    has_meaningful_content = True

                                    # 记录最后一条消息的时间戳
                                    timestamp = data.get("timestamp", "")
                                    if timestamp:
                                        try:
                                            iso_timestamp = timestamp.replace(
                                                "Z", "+00:00"
                                            )
                                            last_message_time = datetime.fromisoformat(
                                                iso_timestamp
                                            )
                                        except (ValueError, OSError):
                                            pass

                    except (json.JSONDecodeError, KeyError):
                        continue

            # 判断会话是否有效：必须有实质性用户内容
            if not has_meaningful_content:
                is_valid = False

        except Exception as e:
            logger.warning(f"读取会话文件 {session_file} 失败: {e}")

        return (
            title,
            first_user_message,
            last_user_message,
            cwd,
            last_message_time,
            is_valid,
        )

    def _extract_message_content(self, data: dict, msg_type: str) -> Optional[str]:
        """从消息数据中提取文本内容（只提取纯文本，过滤 tool_use）

        Args:
            data: JSONL 行的 JSON 数据
            msg_type: 消息类型 (user/assistant)

        Returns:
            提取的文本内容，如果没有文本内容返回 None
        """
        try:
            if msg_type == "user":
                # user 类型：message 字段可能是字符串或字典
                msg = data.get("message", {})
                if isinstance(msg, dict):
                    content = msg.get("content", "")
                else:
                    content = str(msg)

                # 如果 content 是列表（多模态消息），提取文本部分
                if isinstance(content, list):
                    texts = []
                    for item in content:
                        if isinstance(item, dict):
                            if item.get("type") == "text":
                                texts.append(item.get("text", ""))
                            elif item.get("type") == "image":
                                texts.append("[图片]")
                            elif item.get("type") == "file":
                                texts.append("[文件]")
                        elif isinstance(item, str):
                            texts.append(item)
                    content = " ".join(texts)

                return str(content).strip() if content else None

            elif msg_type == "assistant":
                # assistant 类型：content 字段包含内容块
                # 只提取 text 类型，过滤 tool_use
                msg = data.get("message", {})
                content_blocks = msg.get("content", [])

                if isinstance(content_blocks, list):
                    texts = []
                    for block in content_blocks:
                        if isinstance(block, dict) and block.get("type") == "text":
                            texts.append(block.get("text", ""))
                    # 只返回有文本内容的消息
                    return " ".join(texts).strip() if texts else None

                return str(content_blocks).strip() if content_blocks else None

            return None

        except Exception as e:
            logger.debug(f"提取消息内容失败: {e}")
            return None

    async def get_sessions_list(self, chat_id: str) -> List[ClaudeSessionInfo]:
        """获取会话列表"""
        if self._cache:
            cached_list, cached_time = self._cache
            if (datetime.now() - cached_time).total_seconds() < self.CACHE_TTL:
                logger.info(f"使用缓存的会话列表，共 {len(cached_list)} 个")
                return cached_list

        sessions: List[ClaudeSessionInfo] = []
        skipped_count = 0

        try:
            for project_dir in self.claude_projects_dir.iterdir():
                if not project_dir.is_dir():
                    continue

                project_path = self._decode_project_path(project_dir.name)

                for session_file in project_dir.glob("*.jsonl"):
                    if not self._is_main_session_file(session_file.name):
                        skipped_count += 1
                        continue

                    try:
                        stat = session_file.stat()
                        (
                            title,
                            first_user_message,
                            last_user_message,
                            cwd,
                            last_message_time,
                            is_valid,
                        ) = self._extract_session_info(session_file)

                        # 跳过无效会话
                        if not is_valid:
                            skipped_count += 1
                            continue

                        # 使用从文件中读取的 cwd，如果文件中没有则使用 project_path
                        actual_cwd = cwd if cwd else project_path

                        # 使用消息时间戳，如果没有则使用文件修改时间
                        # 确保时间转换为本地时区
                        if last_message_time:
                            # 将 UTC 时间转换为本地时区
                            modified_at = last_message_time.astimezone()
                        else:
                            # 文件修改时间已经是本地时区
                            modified_at = datetime.fromtimestamp(stat.st_mtime)

                        sessions.append(
                            ClaudeSessionInfo(
                                session_id=session_file.stem,
                                title=title,
                                first_user_message=first_user_message,
                                last_user_message=last_user_message,
                                project_path=project_path,
                                cwd=actual_cwd,
                                file_path=str(session_file),
                                modified_at=modified_at,
                                file_size=stat.st_size,
                            )
                        )
                    except Exception as e:
                        logger.warning(f"无法读取会话文件 {session_file}: {e}")
                        continue

            sessions.sort(key=lambda x: x.modified_at, reverse=True)

            self._cache = (sessions, datetime.now())

            logger.info(
                f"找到 {len(sessions)} 个有效会话，跳过 {skipped_count} 个无效/子会话"
            )
            return sessions

        except Exception as e:
            logger.error(f"获取会话列表失败: {e}", exc_info=True)
            return []

    async def send_sessions_list_card(
        self,
        chat_id: str,
        sessions: List[ClaudeSessionInfo],
        page: int = 1,
        page_size: int = 5,
    ) -> None:
        """发送会话列表卡片

        Args:
            chat_id: 聊天ID
            sessions: 所有会话列表
            page: 当前页码（从1开始）
            page_size: 每页显示数量
        """
        if not sessions:
            send_text_message(chat_id, "📭 暂无历史会话")
            return

        # 计算分页信息
        total = len(sessions)
        total_pages = (total + page_size - 1) // page_size if total > 0 else 1

        # 边界检查
        if page < 1:
            page = 1
        elif page > total_pages:
            page = total_pages

        # 计算切片范围
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        paged_sessions = sessions[start_idx:end_idx]

        card_message: dict = {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {
                    "tag": "plain_text",
                    "content": f"📋 Claude Code 历史会话 (第 {page}/{total_pages} 页，共 {total} 个)",
                },
                "template": "blue",
            },
            "elements": [],
        }

        for session in paged_sessions:
            content_lines: list[str] = []
            if session.title:
                content_lines.append(f"**📌 总结**: {session.title}")
            content_lines.append(f"**💬 首条消息**: {session.first_user_message}")
            content_lines.append(f"**💬 最后消息**: {session.last_user_message}")
            content_lines.append(f"**📁 工作目录**: `{session.cwd}`")
            content_lines.append(
                f"**⏰ 最后活跃**: {session.modified_at.strftime('%Y-%m-%d %H:%M')}"
            )

            card_message["elements"].append(
                {
                    "tag": "div",
                    "text": {"tag": "lark_md", "content": "\n".join(content_lines)},
                }
            )

            card_message["elements"].append(
                {
                    "tag": "action",
                    "actions": [
                        {
                            "tag": "button",
                            "text": {"tag": "plain_text", "content": "📋 详情"},
                            "type": "default",
                            "value": {
                                "action": "show_session_detail",
                                "session_id": session.session_id,
                                "file_path": session.file_path,
                                "chat_id": chat_id,
                            },
                        },
                        {
                            "tag": "button",
                            "text": {"tag": "plain_text", "content": "在当前聊天继续"},
                            "type": "primary",
                            "value": {
                                "action": "resume_in_current_chat",
                                "session_id": session.session_id,
                                "chat_id": chat_id,
                            },
                        },
                        {
                            "tag": "button",
                            "text": {"tag": "plain_text", "content": "创建群聊"},
                            "type": "default",
                            "value": {
                                "action": "resume_in_new_group",
                                "session_id": session.session_id,
                                "dir_name": Path(session.project_path).name,
                                "chat_id": chat_id,
                            },
                        },
                    ],
                }
            )

            card_message["elements"].append({"tag": "hr"})

        # 添加翻页按钮
        pagination_actions = []
        if page > 1:
            pagination_actions.append(
                {
                    "tag": "button",
                    "text": {"tag": "plain_text", "content": "⬅️ 上一页"},
                    "type": "default",
                    "value": {
                        "action": "sessions_page_previous",
                        "chat_id": chat_id,
                        "page": page - 1,
                        "page_size": page_size,
                        "total": total,
                    },
                }
            )
        if page < total_pages:
            pagination_actions.append(
                {
                    "tag": "button",
                    "text": {"tag": "plain_text", "content": "➡️ 下一页"},
                    "type": "default",
                    "value": {
                        "action": "sessions_page_next",
                        "chat_id": chat_id,
                        "page": page + 1,
                        "page_size": page_size,
                        "total": total,
                    },
                }
            )

        # 如果有翻页按钮，添加到卡片
        if pagination_actions:
            card_message["elements"].append(
                {
                    "tag": "action",
                    "actions": pagination_actions,
                }
            )
            card_message["elements"].append({"tag": "hr"})

        send_interactive_card(chat_id, card_message)

    async def get_session_detail(
        self, session_id: str, file_path: str
    ) -> Optional[SessionDetailInfo]:
        """获取会话详情"""
        try:
            file = Path(file_path)

            if not file.exists():
                logger.warning(f"会话文件不存在: {file_path}")
                return None

            stat = file.stat()
            message_count = 0
            message_types: dict[str, int] = {}

            with open(file, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        data = json.loads(line)
                        msg_type = data.get("type", "unknown")
                        message_types[msg_type] = message_types.get(msg_type, 0) + 1
                        message_count += 1

                        if message_count > 10000:
                            logger.warning(
                                f"会话文件过大，已处理 {message_count} 条消息，停止统计"
                            )
                            break
                    except (json.JSONDecodeError, KeyError):
                        continue

            return SessionDetailInfo(
                session_id=session_id,
                title=None,
                project_path=file.parent.parent.name,
                file_path=file_path,
                modified_at=datetime.fromtimestamp(stat.st_mtime),
                file_size=stat.st_size,
                message_count=message_count,
                message_types=message_types,
            )

        except Exception as e:
            logger.error(f"获取会话详情失败: {e}", exc_info=True)
            return None

    async def send_session_detail_card(
        self, chat_id: str, detail: SessionDetailInfo
    ) -> None:
        """发送会话详情卡片"""
        type_summary = "\n".join(
            [f"• {k}: {v}" for k, v in detail.message_types.items()]
        )

        card_message: dict = {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": "📄 会话详情"},
                "template": "blue",
            },
            "elements": [
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": f"**🆔 会话 ID**: `{detail.session_id}`\n\n"
                        f"**📁 项目路径**: `{detail.project_path}`\n\n"
                        f"**📄 文件路径**: `{detail.file_path}`\n\n"
                        f"**⏰ 修改时间**: {detail.modified_at.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                        f"**📦 文件大小**: {detail.file_size / 1024:.2f} KB\n\n"
                        f"**💬 消息统计**:\n{type_summary}",
                    },
                },
                {"tag": "hr"},
                {
                    "tag": "action",
                    "actions": [
                        {
                            "tag": "button",
                            "text": {"tag": "plain_text", "content": "← 返回列表"},
                            "type": "default",
                            "value": {
                                "action": "refresh_sessions_list",
                                "chat_id": chat_id,
                            },
                        },
                        {
                            "tag": "button",
                            "text": {"tag": "plain_text", "content": "在当前聊天继续"},
                            "type": "primary",
                            "value": {
                                "action": "resume_in_current_chat",
                                "session_id": detail.session_id,
                                "chat_id": chat_id,
                            },
                        },
                    ],
                },
            ],
        }

        send_interactive_card(chat_id, card_message)

    def get_recent_messages(
        self, session_id: str, file_path: str, limit: int = 10
    ) -> list[RecentMessage]:
        """获取会话的最近消息历史

        Args:
            session_id: 会话 ID
            file_path: 会话文件路径
            limit: 获取消息数量（默认 10）

        Returns:
            消息列表，按时间倒序（最新的在前）
        """
        messages: list[RecentMessage] = []

        try:
            file = Path(file_path)
            if not file.exists():
                logger.warning(f"会话文件不存在: {file_path}")
                return messages

            # 使用字典去重（UUID 作为 key）
            unique_messages: dict[str, dict] = {}

            with open(file, "r", encoding="utf-8") as f:
                for line_index, line in enumerate(f):
                    try:
                        data = json.loads(line)
                        msg_type = data.get("type")
                        msg_uuid = data.get("uuid")

                        # 只处理 user 和 assistant 类型
                        # 排除：file-history-snapshot, summary, tool_use, tool_result
                        if msg_type not in ("user", "assistant"):
                            continue

                        # 跳过元数据消息（如 Caveat 消息）
                        if data.get("isMeta"):
                            continue

                        # 如果没有 UUID，跳过这条消息
                        if not msg_uuid:
                            msg_uuid = f"line-{line_index}"

                        # 如果 UUID 已存在，跳过（去重）
                        if msg_uuid in unique_messages:
                            continue

                        # 提取消息内容（只提取纯文本，过滤 tool_use）
                        content = self._extract_message_content(data, msg_type)
                        if not content:
                            continue

                        # 截断内容（50 字符）
                        if len(content) > 50:
                            content = content[:47] + "..."

                        # 获取时间戳并格式化
                        timestamp = data.get("timestamp", "")
                        formatted_time = ""
                        if timestamp:
                            try:
                                # 时间戳是 ISO 8601 格式字符串（如 "2025-12-24T11:06:16.231Z"）
                                # 将 "Z" 替换为 "+00:00" 以兼容 Python 的 fromisoformat
                                iso_timestamp = timestamp.replace("Z", "+00:00")
                                dt = datetime.fromisoformat(iso_timestamp)
                                # 转换为本地时区
                                local_dt = dt.astimezone()
                                formatted_time = local_dt.strftime("%m-%d %H:%M:%S")
                            except (ValueError, OSError):
                                pass

                        # 存储到字典中（去重）
                        unique_messages[msg_uuid] = {
                            "type": msg_type,
                            "content": content,
                            "timestamp": timestamp,
                            "formatted_time": formatted_time,
                        }

                    except (json.JSONDecodeError, KeyError):
                        continue

            all_messages = list(unique_messages.values())
            if all_messages and all_messages[0].get("timestamp"):
                all_messages.sort(key=lambda x: x["timestamp"], reverse=True)

            # 取前 limit 条消息
            for msg in all_messages[:limit]:
                role_label = "用户" if msg["type"] == "user" else "AI"
                messages.append(
                    RecentMessage(
                        role=role_label,
                        content=msg["content"],
                        timestamp=msg.get("formatted_time"),
                    )
                )

            logger.info(
                f"从会话 {session_id} 提取了 {len(messages)} 条历史消息（已去重）"
            )

        except Exception as e:
            logger.error(f"获取会话 {session_id} 的历史消息失败: {e}", exc_info=True)

        return messages

    def get_messages_for_export(
        self, session_id: str, file_path: str
    ) -> list[RecentMessage]:
        """Return all messages for export without truncation."""
        messages: list[RecentMessage] = []

        try:
            file = Path(file_path)
            if not file.exists():
                logger.warning(f"Session file not found: {file_path}")
                return messages

            unique_messages: dict[str, dict] = {}

            with open(file, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        data = json.loads(line)
                        msg_type = data.get("type")
                        msg_uuid = data.get("uuid")

                        if msg_type not in ("user", "assistant"):
                            continue

                        if data.get("isMeta"):
                            continue

                        if not msg_uuid:
                            continue

                        if msg_uuid in unique_messages:
                            continue

                        content = self._extract_message_content(data, msg_type)
                        if not content:
                            continue

                        timestamp = data.get("timestamp", "")
                        formatted_time = ""
                        if timestamp:
                            try:
                                iso_timestamp = timestamp.replace("Z", "+00:00")
                                dt = datetime.fromisoformat(iso_timestamp)
                                local_dt = dt.astimezone()
                                formatted_time = local_dt.strftime("%m-%d %H:%M:%S")
                            except (ValueError, OSError):
                                pass

                        unique_messages[msg_uuid] = {
                            "type": msg_type,
                            "content": content,
                            "timestamp": timestamp,
                            "formatted_time": formatted_time,
                        }

                    except (json.JSONDecodeError, KeyError):
                        continue

            all_messages = list(unique_messages.values())
            if all_messages and all_messages[0].get("timestamp"):
                all_messages.sort(key=lambda x: x["timestamp"], reverse=True)

            for msg in all_messages:
                role_label = "用户" if msg["type"] == "user" else "AI"
                messages.append(
                    RecentMessage(
                        role=role_label,
                        content=msg["content"],
                        timestamp=msg.get("formatted_time"),
                    )
                )

            logger.info(
                f"Export messages collected from session {session_id}: {len(messages)}"
            )

        except Exception as e:
            logger.error(
                f"Failed to collect export messages for session {session_id}: {e}",
                exc_info=True,
            )

        return messages

    def format_messages_table(self, messages: list[RecentMessage]) -> str:
        """将历史消息格式化为纯文本（每条消息用分隔线分开）

        Args:
            messages: 消息列表

        Returns:
            纯文本格式的消息字符串
        """
        if not messages:
            return "暂无历史消息"

        lines = []
        for msg in messages:
            # 角色对应的 emoji
            role_emoji = "👤" if msg.role == "用户" else "🤖"

            # 时间显示
            time_str = msg.timestamp if msg.timestamp else "--:--:--"

            lines.append(f"{role_emoji} {msg.role} ({time_str})")
            lines.append(msg.content)
            lines.append("---")  # 分隔线

        return "\n".join(lines)


# 全局服务实例
sessions_service = SessionsService()
