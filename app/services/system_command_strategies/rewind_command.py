"""Rewind command strategy - 撤回未提交的 Git 变更"""

import os
import subprocess
from typing import Dict, List

from app.client.agent_client_facade import agent_client
from app.client.lark_http_api import send_interactive_card, send_text_message
from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
    CommandResult,
    SystemCommandContext,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


def _parse_git_diff_stat(diff_stat_output: str) -> list:
    """解析git diff --stat输出，返回文件列表"""
    files = []
    if not diff_stat_output:
        return files

    lines = diff_stat_output.strip().split("\n")
    # 处理每一行，格式："filename | 10 +++-----"
    for line in lines[:-1]:  # 最后一行是总结，跳过
        if "|" in line:
            parts = line.split("|")
            if len(parts) >= 2:
                filename = parts[0].strip()
                changes = parts[1].strip()
                # 解析变更数，格式："82 ++++++-" 或 "82 插入(+), 43 删除(-)"
                import re

                change_match = re.search(r"(\d+)\s+([+-]+)", changes)
                if change_match:
                    total_changes = int(change_match.group(1))
                    change_graph = change_match.group(2)
                    # 从图形表示中估算插入和删除数量
                    # Git 的图形表示中，+ 和 - 的比例大致反映插入/删除比例
                    plus_count = change_graph.count("+")
                    minus_count = change_graph.count("-")

                    # 根据比例估算实际的插入和删除行数
                    if plus_count + minus_count > 0:
                        insertion_ratio = plus_count / (plus_count + minus_count)
                        estimated_insertions = round(total_changes * insertion_ratio)
                        estimated_deletions = total_changes - estimated_insertions
                    else:
                        estimated_insertions = total_changes
                        estimated_deletions = 0

                    files.append(
                        {
                            "filename": filename,
                            "changes": changes,
                            "insertions": estimated_insertions,
                            "deletions": estimated_deletions,
                            "total_changes": total_changes,
                        }
                    )
    return files


def _get_detailed_git_changes(cwd: str) -> tuple[List[dict], str]:
    """获取详细的Git变更信息

    Args:
        cwd: Git仓库工作目录

    Returns:
        (文件列表, 详细diff内容)
    """
    files = []
    detailed_diffs = []

    # 1. 获取未暂存的变更（已跟踪文件）
    unstaged_result = subprocess.run(
        ["git", "diff", "--stat"], capture_output=True, text=True, cwd=cwd
    )
    if unstaged_result.returncode == 0 and unstaged_result.stdout.strip():
        files.extend(_parse_git_diff_stat(unstaged_result.stdout.strip()))
        # 获取详细diff
        unstaged_diff_result = subprocess.run(
            ["git", "diff"], capture_output=True, text=True, cwd=cwd
        )
        if unstaged_diff_result.returncode == 0:
            detailed_diffs.append(unstaged_diff_result.stdout)

    # 2. 获取暂存区的变更（包括新文件）
    staged_result = subprocess.run(
        ["git", "diff", "--cached", "--stat"], capture_output=True, text=True, cwd=cwd
    )
    if staged_result.returncode == 0 and staged_result.stdout.strip():
        staged_files = _parse_git_diff_stat(staged_result.stdout.strip())
        # 标记为暂存区文件
        for f in staged_files:
            f["staged"] = True
        files.extend(staged_files)
        # 获取暂存区详细diff
        staged_diff_result = subprocess.run(
            ["git", "diff", "--cached"], capture_output=True, text=True, cwd=cwd
        )
        if staged_diff_result.returncode == 0:
            detailed_diffs.append(staged_diff_result.stdout)

    # 3. 获取未跟踪的新文件
    untracked_result = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard"],
        capture_output=True,
        text=True,
        cwd=cwd,
    )
    if untracked_result.returncode == 0 and untracked_result.stdout.strip():
        for filename in untracked_result.stdout.strip().split("\n"):
            if filename.strip():
                files.append(
                    {
                        "filename": filename.strip(),
                        "changes": "新文件",
                        "insertions": 0,
                        "deletions": 0,
                        "total_changes": 0,
                        "untracked": True,
                    }
                )

                # 尝试读取新文件内容用于显示
                try:
                    repo_root_result = subprocess.run(
                        ["git", "rev-parse", "--show-toplevel"],
                        capture_output=True,
                        text=True,
                        cwd=cwd,
                    )
                    if repo_root_result.returncode == 0:
                        repo_root = repo_root_result.stdout.strip()
                        file_path = os.path.join(repo_root, filename.strip())
                        with open(file_path, "r", encoding="utf-8") as f:
                            content = f.read()
                        # 创建新文件的diff格式
                        diff_content = (
                            f"diff --git a/{filename} b/{filename}\nnew file mode 100644\nindex 0000000..0000000\n--- /dev/null\n+++ b/{filename}\n@@ -0,0 +1,{len(content.splitlines())} @@\n"
                            + "\n".join(f"+{line}" for line in content.splitlines())
                        )
                        detailed_diffs.append(diff_content)
                except Exception:
                    pass  # 如果无法读取文件内容，跳过

    # 合并所有diff内容
    detailed_diff = "\n".join(detailed_diffs) if detailed_diffs else ""

    return files, detailed_diff


def _detect_git_changes(cwd: str) -> Dict[str, int]:
    """检测 Git 变更状态

    Args:
        cwd: Git 仓库工作目录

    Returns:
        包含变更统计的字典: {'staged': int, 'unstaged': int, 'untracked': int, 'has_changes': bool}
    """
    result = {"staged": 0, "unstaged": 0, "untracked": 0, "has_changes": False}

    try:
        # 检查已暂存的变更
        staged_result = subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=10,
        )
        if staged_result.returncode == 0:
            staged_files = [f for f in staged_result.stdout.strip().split("\n") if f]
            result["staged"] = len(staged_files)

        # 检查未暂存的变更
        unstaged_result = subprocess.run(
            ["git", "diff", "--name-only"],
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=10,
        )
        if unstaged_result.returncode == 0:
            unstaged_files = [
                f for f in unstaged_result.stdout.strip().split("\n") if f
            ]
            result["unstaged"] = len(unstaged_files)

        # 检查未跟踪的文件
        untracked_result = subprocess.run(
            ["git", "ls-files", "--others", "--exclude-standard"],
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=10,
        )
        if untracked_result.returncode == 0:
            untracked_files = [
                f for f in untracked_result.stdout.strip().split("\n") if f
            ]
            result["untracked"] = len(untracked_files)

        result["has_changes"] = (
            result["staged"] > 0 or result["unstaged"] > 0 or result["untracked"] > 0
        )

    except subprocess.TimeoutExpired:
        logger.warning(f"检测 Git 变更超时 - CWD: {cwd}")
    except Exception as e:
        logger.warning(f"检测 Git 变更失败 - CWD: {cwd}, Error: {e}")

    return result


def _create_rewind_confirm_card(
    chat_id: str, user_id: str, files: List[dict], detailed_diff: str = ""
) -> Dict:
    """创建撤回确认卡片

    Args:
        chat_id: 聊天 ID
        user_id: 用户 ID
        files: 文件变更详情列表
        detailed_diff: 详细diff内容

    Returns:
        飞书卡片内容
    """
    # 计算总统计
    total_insertions = sum(f["insertions"] for f in files)
    total_deletions = sum(f["deletions"] for f in files)

    # 构建变更摘要
    summary_parts = []

    # 分类统计
    untracked_count = sum(1 for f in files if f.get("untracked"))
    staged_count = sum(1 for f in files if f.get("staged"))
    modified_count = len(files) - untracked_count - staged_count

    if modified_count > 0:
        summary_parts.append(f"📝 已修改: {modified_count} 个")
    if staged_count > 0:
        summary_parts.append(f"📤 已暂存: {staged_count} 个")
    if untracked_count > 0:
        summary_parts.append(f"✨ 新文件: {untracked_count} 个")
    if total_insertions > 0:
        summary_parts.append(f"➕ 新增行数: {total_insertions} 行")
    if total_deletions > 0:
        summary_parts.append(f"➖ 删除行数: {total_deletions} 行")

    summary = "\n".join(summary_parts)

    # 构建卡片元素
    elements = [
        {
            "tag": "markdown",
            "content": f"检测到以下未提交的变更，确认撤回吗？\n\n**📊 变更统计：**\n{summary}\n\n⚠️ **此操作不可恢复，请谨慎操作！**",
        }
    ]

    # 添加文件列表（限制显示数量）
    if files:
        elements.append({"tag": "hr"})

        display_files = files[:10]  # 最多显示10个文件

        for file in display_files:
            # 文件状态标识
            if file.get("untracked"):
                status_emoji = "✨"  # 新文件
                change_text = "新文件"
            elif file.get("staged"):
                status_emoji = "📤"  # 已暂存
                change_text = f"🟢+{file['insertions']} 🔴-{file['deletions']}"
            else:
                status_emoji = "📝"  # 已修改
                # 根据文件类型选择图标
                if file["filename"].endswith(".py"):
                    status_emoji = "🐍"
                elif file["filename"].endswith((".js", ".ts")):
                    status_emoji = "📜"
                elif file["filename"].endswith(".md"):
                    status_emoji = "📄"
                change_text = f"🟢+{file['insertions']} 🔴-{file['deletions']}"

            elements.append(
                {
                    "tag": "div",
                    "fields": [
                        {
                            "is_short": True,
                            "text": {
                                "tag": "lark_md",
                                "content": f"{status_emoji} **{file['filename']}**",
                            },
                        },
                        {
                            "is_short": True,
                            "text": {"tag": "lark_md", "content": change_text},
                        },
                    ],
                }
            )

        if len(files) > 10:
            elements.append(
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": f"📈 还有 {len(files) - 10} 个文件...",
                    },
                }
            )

    # 添加确认和取消按钮
    elements.append(
        {
            "tag": "action",
            "actions": [
                {
                    "tag": "button",
                    "text": {"tag": "plain_text", "content": "✅ 确认撤回"},
                    "type": "danger",
                    "value": {
                        "action": "confirm_rewind",
                        "chat_id": chat_id,
                        "user_id": user_id,
                    },
                },
                {
                    "tag": "button",
                    "text": {"tag": "plain_text", "content": "❌ 取消"},
                    "type": "default",
                    "value": {"action": "cancel_rewind", "chat_id": chat_id},
                },
            ],
        }
    )

    card_content = {
        "header": {
            "title": {"tag": "plain_text", "content": "⚠️ 确认撤回变更"},
            "template": "orange",
        },
        "elements": elements,
    }

    return card_content


class RewindCommandStrategy(BaseSystemCommandStrategy):
    """策略：撤回未提交的 Git 变更"""

    @property
    def command_name(self) -> str:
        return "/rewind"

    @property
    def description(self) -> str:
        return "撤回未提交的 Git 变更（需要确认）"

    async def execute(self, context: SystemCommandContext) -> CommandResult:
        """执行撤回命令 - 先显示变更详情，再发送确认卡片"""
        try:
            chat_id = context.chat_id
            user_id = context.user_id

            # 获取当前会话的工作目录
            session = await agent_client.ensure_chat_session(chat_id)
            cwd = str(getattr(session, "cwd", "") or "")

            if not cwd:
                send_text_message(chat_id, "❌ 无法获取工作目录")
                return CommandResult(success=False, error="无法获取工作目录")

            logger.info(
                "执行 /rewind 命令",
                extra={"chat_id": chat_id, "user_id": user_id, "cwd": cwd},
            )

            # 获取详细的 Git 变更信息
            files, detailed_diff = _get_detailed_git_changes(cwd)

            if not files:
                send_text_message(chat_id, "📭 当前没有未提交的变更")
                return CommandResult(success=True, message="没有需要撤回的变更")

            # 首先发送变更概览卡片（类似 /gitdiff）
            from app.handler.command_handler import _create_gitdiff_card

            summary = f"共 {len(files)} 个文件有变更"
            overview_card = _create_gitdiff_card(files, summary, detailed_diff)
            send_interactive_card(chat_id, overview_card)

            # 然后发送确认卡片
            confirm_card = _create_rewind_confirm_card(
                chat_id, user_id or "", files, detailed_diff
            )
            send_interactive_card(chat_id, confirm_card)

            logger.info(
                "发送撤回确认卡片",
                extra={
                    "chat_id": chat_id,
                    "files_count": len(files),
                    "has_staged": any(f.get("staged") for f in files),
                    "has_untracked": any(f.get("untracked") for f in files),
                },
            )

            return CommandResult(
                success=True,
                message="已发送变更详情和撤回确认卡片",
                data={"files_count": len(files)},
            )

        except FileNotFoundError:
            logger.error("未找到 git 命令")
            send_text_message(chat_id, "❌ 未找到 git 命令，请确保已安装 Git")
            return CommandResult(success=False, error="未找到 git 命令")
        except Exception as e:
            logger.error(
                f"执行 /rewind 命令失败 - Chat: {chat_id}, Error: {e}", exc_info=True
            )
            send_text_message(chat_id, f"❌ 执行撤回命令时出现错误: {str(e)}")
            return CommandResult(success=False, error=str(e))
