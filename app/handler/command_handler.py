import os
import re
from pathlib import Path
from typing import List

from pydantic import BaseModel

from app.client.agent_client_facade import agent_client
from app.client.lark_http_api import send_interactive_card, send_text_message
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class SubdirectoryInfo(BaseModel):
    """子目录信息模型"""

    name: str
    path: str
    parent: str
    has_children: bool
    can_browse: bool
    current_depth: int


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


def _create_gitdiff_card(files: list, summary: str, detailed_diff: str = "") -> dict:
    """创建git diff的飞书卡片"""
    # 计算总统计
    total_insertions = sum(f["insertions"] for f in files)
    total_deletions = sum(f["deletions"] for f in files)

    # 构建卡片内容
    elements = []

    # 头部统计信息 - 分类统计
    untracked_count = sum(1 for f in files if f.get("untracked"))
    staged_count = sum(1 for f in files if f.get("staged"))
    modified_count = len(files) - untracked_count - staged_count

    stats_content = f"**📊 变更概览**\n• 📁 总文件数: {len(files)} 个"
    if modified_count > 0:
        stats_content += f"\n• 📝 已修改: {modified_count} 个"
    if staged_count > 0:
        stats_content += f"\n• 📤 已暂存: {staged_count} 个"
    if untracked_count > 0:
        stats_content += f"\n• ✨ 新文件: {untracked_count} 个"
    if total_insertions > 0:
        stats_content += f"\n• ➕ 新增行数: {total_insertions} 行"
    if total_deletions > 0:
        stats_content += f"\n• ➖ 删除行数: {total_deletions} 行"

    elements.append(
        {"tag": "div", "text": {"tag": "lark_md", "content": stats_content}}
    )

    elements.append({"tag": "hr"})

    # 文件列表（限制显示数量）
    display_files = files[:20]  # 最多显示10个文件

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

    if len(files) > 20:
        elements.append(
            {
                "tag": "div",
                "text": {
                    "tag": "lark_md",
                    "content": f"📈 还有 {len(files) - 20} 个文件...",
                },
            }
        )

    # 如果有详细diff且不太长，显示预览
    if detailed_diff and len(detailed_diff) < 1000:
        elements.append({"tag": "hr"})
        elements.append(
            {"tag": "div", "text": {"tag": "lark_md", "content": "**🔍 变更预览**"}}
        )
        elements.append(
            {"tag": "markdown", "content": f"```diff\n{detailed_diff[:500]}\n```"}
        )
        if len(detailed_diff) > 500:
            elements.append(
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": "⚠️ 内容被截断，完整diff请在终端查看",
                    },
                }
            )

    card_content = {
        "header": {
            "title": {"tag": "plain_text", "content": "🚀 Git 变更详情"},
            "template": "blue",
        },
        "elements": elements,
    }

    return card_content


def _create_file_diff_card(filename: str, diff_content: str) -> dict:
    """为单个文件创建diff详情的飞书卡片"""
    # 解析diff内容，提取关键信息
    lines = diff_content.split("\n")
    file_changes = []
    current_hunk = []

    for line in lines:
        if line.startswith("@@"):
            if current_hunk:
                file_changes.append("\n".join(current_hunk))
                current_hunk = []
            current_hunk.append(line)
        elif current_hunk:
            current_hunk.append(line)

    if current_hunk:
        file_changes.append("\n".join(current_hunk))

    # 限制显示的变更块数量
    display_changes = file_changes[:10]  # 最多显示10个变更块

    elements = []

    # 文件头部信息
    elements.append(
        {
            "tag": "div",
            "text": {"tag": "lark_md", "content": f"**📄 文件详情: {filename}**"},
        }
    )

    elements.append({"tag": "hr"})

    # 显示变更块 - 使用颜色标记
    for i, change in enumerate(display_changes):
        if i > 0:
            elements.append({"tag": "hr"})

        # 处理变更块，添加颜色标记
        change_lines = change.split("\n")
        colored_lines = []

        for line in change_lines:
            if line.startswith("+") and not line.startswith("+++"):
                # 新增行 - 绿色背景
                colored_lines.append(f"<font color='green'>▶ {line}</font>")
            elif line.startswith("-") and not line.startswith("---"):
                # 删除行 - 红色背景
                colored_lines.append(f"<font color='red'>▶ {line}</font>")
            elif line.startswith("@@"):
                # 行号信息 - 蓝色
                colored_lines.append(f"<font color='blue'>{line}</font>")
            else:
                # 上下文行 - 灰色
                colored_lines.append(f"<font color='grey'>{line}</font>")

        # 使用lark_md标签支持颜色显示
        colored_content = "\n".join(colored_lines)

        elements.append(
            {
                "tag": "div",
                "text": {
                    "tag": "lark_md",
                    "content": f"**变更块 {i+1}:**\n{colored_content}",
                },
            }
        )

    if len(file_changes) > 10:
        elements.append(
            {
                "tag": "div",
                "text": {
                    "tag": "lark_md",
                    "content": f"📈 还有 {len(file_changes) - 10} 个变更块...",
                },
            }
        )

    card_content = {
        "header": {
            "title": {"tag": "plain_text", "content": f"📝 {filename}"},
            "template": "green" if len(display_changes) > 0 else "grey",
        },
        "elements": elements,
    }

    return card_content


def get_subdirectories(
    path: str, max_count: int = 30, max_depth: int = 5, base_depth: int = 0
) -> List[SubdirectoryInfo]:
    """获取指定路径下的子目录列表，包含深度和可浏览信息

    Args:
        path: 要扫描的目录路径
        max_count: 最多返回的子目录数量
        max_depth: 最大浏览深度限制
        base_depth: 根目录的深度（用于计算相对深度）

    Returns:
        子目录列表，包含 name, path, has_children, can_browse, current_depth 等字段
    """
    subdirs = []
    try:
        # 计算当前目录的相对深度
        current_depth = base_depth

        with os.scandir(path) as entries:
            for entry in entries:
                # 跳过隐藏目录和符号链接
                if (
                    entry.is_dir(follow_symlinks=False)
                    and not entry.name.startswith(".")
                    and not entry.is_symlink()
                ):
                    # 检查该目录是否包含子目录
                    has_children = False
                    try:
                        with os.scandir(entry.path) as sub_entries:
                            for sub_entry in sub_entries:
                                if sub_entry.is_dir() and not sub_entry.name.startswith(
                                    "."
                                ):
                                    has_children = True
                                    break
                    except (PermissionError, Exception):
                        pass

                    # 判断是否可以继续浏览（子目录的深度是当前深度+1）
                    can_browse = has_children and (current_depth + 1 < max_depth)

                    subdirs.append(
                        SubdirectoryInfo(
                            name=entry.name,
                            path=entry.path,
                            parent=os.path.basename(path),
                            has_children=has_children,
                            can_browse=can_browse,
                            current_depth=current_depth,
                        )
                    )
        # 按名称排序
        subdirs.sort(key=lambda x: x.name.lower())
    except PermissionError:
        logger.warning(f"没有权限访问目录: {path}")
    except Exception as e:
        logger.error(f"读取目录失败 {path}: {e}", exc_info=True)
    return subdirs[:max_count]  # 限制数量避免消息过长


def _find_base_path(current_path: str, base_paths: List[str]) -> str:
    """找到当前路径属于哪个根目录

    Args:
        current_path: 当前路径
        base_paths: 配置的根目录列表

    Returns:
        匹配的根目录，如果没有匹配则返回当前路径的父目录
    """
    # 规范化路径用于比较
    current_real = os.path.realpath(current_path)

    # 按长度降序排序，优先匹配更具体的路径
    sorted_bases = sorted(base_paths, key=lambda x: len(x), reverse=True)

    for base in sorted_bases:
        base_real = os.path.realpath(base)
        if current_real.startswith(base_real + os.sep) or current_real == base_real:
            return base_real

    # 如果没有匹配，返回当前路径的父目录作为 fallback
    return os.path.dirname(current_real)


def _calculate_relative_depth(current_path: str, base_path: str) -> int:
    """计算相对深度

    Args:
        current_path: 当前路径
        base_path: 根目录路径

    Returns:
        相对深度（根目录为 0）
    """
    rel_path = os.path.relpath(current_path, base_path)
    if rel_path == ".":
        return 0
    # 计算路径中的目录数量，至少为 1（直接子目录）
    parts = rel_path.split(os.sep)
    return len(parts)


def _build_breadcrumb(current_path: str, base_paths: List[str]) -> str:
    """构建图标版面包屑导航

    Args:
        current_path: 当前浏览的目录路径
        base_paths: 配置的根目录列表

    Returns:
        面包屑字符串，如 "🏠 dev > 📂 lark-code-bot > 📄 services"
    """
    # 找到属于哪个根目录
    base_path = _find_base_path(current_path, base_paths)

    # 计算相对路径
    try:
        rel_path = os.path.relpath(current_path, base_path)
    except ValueError:
        # 跨驱动器等异常情况，直接返回路径
        return f"📄 {os.path.basename(current_path)}"

    if rel_path == ".":
        # 在根目录
        return f"🏠 {os.path.basename(base_path)}"

    parts = rel_path.split(os.sep)

    # 构建面包屑
    icons = []
    for i, part in enumerate(parts):
        if i == 0:
            icons.append(f"🏠 {part}")
        elif i == len(parts) - 1:
            icons.append(f"📄 {part}")
        else:
            icons.append(f"📂 {part}")

    return " > ".join(icons)


async def _handle_list_command(chat_id: str, user_id: str = None):
    """处理/list命令 - 显示配置工作目录的子目录列表"""
    try:
        # 获取配置的工作目录列表
        available_dirs = settings.AVAILABLE_DIRECTORIES

        if not available_dirs:
            send_text_message(chat_id, "📭 没有配置可用的工作目录")
            return

        all_subdirs = []

        # 遍历所有配置的工作目录，收集子目录
        for dir_path in available_dirs:
            if os.path.exists(dir_path) and os.path.isdir(dir_path):
                subdirs = get_subdirectories(
                    dir_path,
                    max_count=settings.MAX_SUBDIRS_PER_PAGE,
                    max_depth=settings.MAX_BROWSE_DEPTH,
                    base_depth=0,  # 根目录深度为 0
                )
                all_subdirs.extend(subdirs)

        if not all_subdirs:
            send_text_message(chat_id, "📭 配置的工作目录下没有找到子目录")
            return

        # 创建交互式卡片消息
        card_message = {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": "📂 选择工作目录"},
                "template": "blue",
            },
            "elements": [
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": "**点击选择子目录作为工作空间:**",
                    },
                },
                {"tag": "hr"},
            ],
        }

        # 按父目录分组显示子目录
        current_parent = None
        for subdir in all_subdirs[: settings.MAX_SUBDIRS_PER_PAGE]:
            if subdir.parent != current_parent:
                # 新分组，添加分隔
                if current_parent is not None:
                    card_message["elements"].append({"tag": "hr"})
                current_parent = subdir.parent
                card_message["elements"].append(
                    {
                        "tag": "div",
                        "text": {
                            "tag": "lark_md",
                            "content": f"**📍 {current_parent}/**",
                        },
                    }
                )

            # 添加子目录选项
            card_message["elements"].append(
                {
                    "tag": "div",
                    "text": {"tag": "lark_md", "content": f"📁 {subdir.name}"},
                }
            )

            # 构建按钮列表
            actions = []

            # 如果可以继续浏览，添加"进入此目录"按钮
            if subdir.can_browse:
                actions.append(
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "👣 进入此目录"},
                        "type": "default",
                        "value": {
                            "action": "browse_directory",
                            "path": subdir.path,
                            "chat_id": chat_id,
                            "user_id": user_id,
                        },
                    }
                )

            # 添加"选择"按钮
            actions.append(
                {
                    "tag": "button",
                    "text": {"tag": "plain_text", "content": "✅ 选择"},
                    "type": "primary",
                    "value": {
                        "action": "select_and_set_cwd",
                        "path": subdir.path,
                        "chat_id": chat_id,
                        "user_id": user_id,
                    },
                }
            )

            # 添加"创建群聊"按钮
            actions.append(
                {
                    "tag": "button",
                    "text": {"tag": "plain_text", "content": "创建群聊"},
                    "type": "default",
                    "value": {
                        "action": "create_group_chat",
                        "path": subdir.path,
                        "dir_name": subdir.name,
                        "chat_id": chat_id,
                        "user_id": user_id,
                    },
                }
            )

            card_message["elements"].append({"tag": "action", "actions": actions})

            # 如果启用了add_dirs功能，添加"添加到工作空间"按钮
            if settings.ADD_DIRS_ENABLED:
                card_message["elements"][-1]["actions"].append(
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "添加到工作空间"},
                        "type": "default",
                        "value": {
                            "action": "add_to_workspace",
                            "path": subdir.path,
                            "chat_id": chat_id,
                            "user_id": user_id,
                        },
                    }
                )

        send_interactive_card(chat_id, card_message)

    except Exception as e:
        logger.error(f"处理/list命令失败: {e}", exc_info=True)
        send_text_message(chat_id, "❌ 处理/list命令时出现错误")


async def _handle_dirs_command(chat_id: str, user_id: str = None):
    """处理/dirs命令 - 显示当前工作空间目录"""
    try:
        session = await agent_client.ensure_chat_session(chat_id)
        add_dirs = list(getattr(session, "add_dirs", []) or [])

        if not add_dirs:
            send_text_message(chat_id, "📭 当前工作空间中没有附加目录")
            return

        # 创建交互式卡片消息
        card_message = {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": "📂 当前工作空间目录"},
                "template": "blue",
            },
            "elements": [
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": f"**当前工作空间共有 {len(add_dirs)} 个附加目录:**",
                    },
                },
                {"tag": "hr"},
            ],
        }

        # 显示每个目录的信息
        for dir_path in add_dirs:

            card_message["elements"].append(
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": f"**📍 {Path(dir_path).name}**",
                    },
                }
            )

            # 添加移除按钮
            card_message["elements"].append(
                {
                    "tag": "action",
                    "actions": [
                        {
                            "tag": "button",
                            "text": {"tag": "plain_text", "content": "移除"},
                            "type": "danger",
                            "value": {
                                "action": "remove_from_workspace",
                                "path": dir_path,
                                "chat_id": chat_id,
                                "user_id": user_id,
                            },
                        }
                    ],
                }
            )

            card_message["elements"].append({"tag": "hr"})

        send_interactive_card(chat_id, card_message)

    except Exception as e:
        logger.error(f"处理/dirs命令失败: {e}", exc_info=True)
        send_text_message(chat_id, "❌ 处理/dirs命令时出现错误")


async def _handle_gitdiff_command(chat_id: str):
    """处理/gitdiff命令 - 显示当前分支的Git变更（飞书卡片版）"""
    try:
        import subprocess

        # 确保有会话（用于获取 cwd）
        session = await agent_client.ensure_chat_session(chat_id)
        if not session or not session.cwd:
            send_text_message(chat_id, "❌ 无法获取用户会话，请先发送消息建立连接")
            return

        # 从会话中获取工作目录
        cwd = session.cwd

        # 获取各类git变更信息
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
            ["git", "diff", "--cached", "--stat"],
            capture_output=True,
            text=True,
            cwd=cwd,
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

        if not files:
            send_text_message(chat_id, "📭 当前没有未提交的变更")
            return

        # 合并所有diff内容
        detailed_diff = "\n".join(detailed_diffs) if detailed_diffs else ""

        # 创建飞书卡片
        summary = f"共 {len(files)} 个文件有变更"
        card_content = _create_gitdiff_card(files, summary, detailed_diff)

        # 发送卡片消息
        send_interactive_card(chat_id, card_content)

        # 为每个文件发送详细的diff卡片
        if files:
            # 获取git仓库根目录
            repo_root_result = subprocess.run(
                ["git", "rev-parse", "--show-toplevel"],
                capture_output=True,
                text=True,
                cwd=cwd,
            )
            if repo_root_result.returncode == 0:
                repo_root = repo_root_result.stdout.strip()
                # 获取每个文件的详细diff
                for file_info in files[:5]:  # 限制显示前5个文件的详细变更
                    filename = file_info["filename"]

                    # 根据文件类型获取不同的diff信息
                    if file_info.get("untracked"):
                        # 对于未跟踪的新文件，显示文件内容
                        try:
                            file_path = os.path.join(repo_root, filename)
                            with open(file_path, "r", encoding="utf-8") as f:
                                content = f.read()
                            # 创建新文件的diff格式
                            diff_content = (
                                f"diff --git a/{filename} b/{filename}\nnew file mode 100644\nindex 0000000..0000000\n--- /dev/null\n+++ b/{filename}\n@@ -0,0 +1,{len(content.splitlines())} @@\n"
                                + "\n".join(f"+{line}" for line in content.splitlines())
                            )
                            file_card = _create_file_diff_card(filename, diff_content)
                            send_interactive_card(chat_id, file_card)
                        except Exception as e:
                            logger.warning(f"读取未跟踪文件 {filename} 失败: {e}")
                    elif file_info.get("staged"):
                        # 对于暂存区的文件，使用 --cached 参数
                        file_diff_result = subprocess.run(
                            ["git", "diff", "--cached", filename],
                            capture_output=True,
                            text=True,
                            cwd=repo_root,
                        )
                        if (
                            file_diff_result.returncode == 0
                            and file_diff_result.stdout.strip()
                        ):
                            file_card = _create_file_diff_card(
                                filename, file_diff_result.stdout
                            )
                            send_interactive_card(chat_id, file_card)
                    else:
                        # 对于未暂存的变更，使用普通 diff
                        file_diff_result = subprocess.run(
                            ["git", "diff", filename],
                            capture_output=True,
                            text=True,
                            cwd=repo_root,
                        )
                        if (
                            file_diff_result.returncode == 0
                            and file_diff_result.stdout.strip()
                        ):
                            file_card = _create_file_diff_card(
                                filename, file_diff_result.stdout
                            )
                            send_interactive_card(chat_id, file_card)

    except FileNotFoundError:
        send_text_message(chat_id, "❌ 未找到git命令，请确保已安装Git")
    except Exception as e:
        logger.error(f"处理/gitdiff命令失败: {e}", exc_info=True)
        send_text_message(chat_id, f"❌ 处理/gitdiff命令时出现错误: {str(e)}")
