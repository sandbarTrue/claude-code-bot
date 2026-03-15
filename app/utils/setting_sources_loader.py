"""
Setting Sources 配置加载模块
用于从项目目录加载 .claude/CLAUDE.md 配置
"""

import os
from typing import List, Optional

from app.utils.logger import get_logger

logger = get_logger(__name__)

# CLAUDE.md 配置文件相对路径
CLAUDE_MD_RELATIVE_PATH = os.path.join(".claude", "CLAUDE.md")


def load_setting_sources(cwd: str) -> Optional[List[str]]:
    """
    检测并返回项目配置源，存在 CLAUDE.md 时返回 ["project"]

    搜索顺序：
    1. 当前工作目录 (cwd) 下的 .claude/CLAUDE.md
    2. 当前工作目录的直接子目录（只搜索一级）下的 .claude/CLAUDE.md
    3. 向上查找父目录（最多向上查找 3 级）下的 .claude/CLAUDE.md

    Args:
        cwd: 工作目录路径

    Returns:
        找到配置文件时返回 ["project"]，否则返回 None
    """
    abs_cwd = os.path.abspath(cwd)
    logger.debug(f"开始搜索 CLAUDE.md 配置文件 - 搜索起点: {abs_cwd}")

    # 1. 首先检查当前目录
    claude_md_path = os.path.join(abs_cwd, CLAUDE_MD_RELATIVE_PATH)
    if os.path.isfile(claude_md_path):
        logger.info(f"检测到 CLAUDE.md 配置文件 - path: {claude_md_path}")
        return ["project"]

    # 2. 搜索直接子目录（只搜索一级）
    try:
        for entry in os.scandir(abs_cwd):
            if entry.is_dir() and not entry.name.startswith("."):
                claude_md_path = os.path.join(entry.path, CLAUDE_MD_RELATIVE_PATH)
                if os.path.isfile(claude_md_path):
                    logger.info(
                        f"检测到 CLAUDE.md 配置文件（子目录）- path: {claude_md_path}"
                    )
                    return ["project"]
    except PermissionError:
        logger.warning(f"无权访问目录: {abs_cwd}")
    except FileNotFoundError:
        logger.debug(f"目录不存在: {abs_cwd}")

    # 3. 向上查找父目录（最多 3 级）
    search_path = abs_cwd
    for _ in range(3):
        parent_path = os.path.dirname(search_path)
        if parent_path == search_path:
            break  # 已到根目录
        search_path = parent_path

        claude_md_path = os.path.join(search_path, CLAUDE_MD_RELATIVE_PATH)
        if os.path.isfile(claude_md_path):
            logger.info(f"检测到 CLAUDE.md 配置文件（父目录）- path: {claude_md_path}")
            return ["project"]

    logger.debug(f"未找到 CLAUDE.md 配置文件 - 搜索起点: {cwd}")
    return None


def get_claude_md_path(cwd: str) -> Optional[str]:
    """
    获取 CLAUDE.md 文件的完整路径

    使用与 load_setting_sources() 相同的搜索策略

    Args:
        cwd: 工作目录路径

    Returns:
        找到配置文件时返回完整路径，否则返回 None
    """
    abs_cwd = os.path.abspath(cwd)

    # 1. 首先检查当前目录
    claude_md_path = os.path.join(abs_cwd, CLAUDE_MD_RELATIVE_PATH)
    if os.path.isfile(claude_md_path):
        return claude_md_path

    # 2. 搜索直接子目录（只搜索一级）
    try:
        for entry in os.scandir(abs_cwd):
            if entry.is_dir() and not entry.name.startswith("."):
                claude_md_path = os.path.join(entry.path, CLAUDE_MD_RELATIVE_PATH)
                if os.path.isfile(claude_md_path):
                    return claude_md_path
    except (PermissionError, FileNotFoundError):
        pass

    # 3. 向上查找父目录（最多 3 级）
    search_path = abs_cwd
    for _ in range(3):
        parent_path = os.path.dirname(search_path)
        if parent_path == search_path:
            break
        search_path = parent_path

        claude_md_path = os.path.join(search_path, CLAUDE_MD_RELATIVE_PATH)
        if os.path.isfile(claude_md_path):
            return claude_md_path

    return None
