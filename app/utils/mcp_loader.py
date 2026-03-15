"""
MCP 配置加载模块
用于从项目目录加载 .mcp.json 配置
"""

import json
import os
from typing import Any, Dict, List

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

# MCP 配置文件名
MCP_CONFIG_FILENAME = ".mcp.json"


def _load_mcp_config(cwd: str) -> Dict[str, Any]:
    """
    从指定地址加载 MCP 配置
    如果地址是文件：直接加载

    会按以下顺序查找 .mcp.json 文件：
    1. 当前工作目录 (cwd)
    2. 当前工作目录的直接子目录（只搜索一级）
    3. 当前工作目录的父目录（最多向上查找 3 级）

    Args:
        cwd: 工作目录路径

    Returns:
        MCP 服务器配置字典，格式为 {server_name: server_config}
    """
    if not cwd:
        return {}
    if os.path.isfile(cwd):
        return _load_mcp_file(cwd)
    mcp_servers = {}
    abs_cwd = os.path.abspath(cwd)

    # 1. 首先检查当前目录
    mcp_file = os.path.join(abs_cwd, MCP_CONFIG_FILENAME)
    if os.path.exists(mcp_file):
        loaded = _load_mcp_file(mcp_file)
        if loaded:
            return loaded

    # 2. 搜索直接子目录（只搜索一级）
    try:
        for entry in os.scandir(abs_cwd):
            if entry.is_dir() and not entry.name.startswith("."):
                mcp_file = os.path.join(entry.path, MCP_CONFIG_FILENAME)
                if os.path.exists(mcp_file):
                    loaded = _load_mcp_file(mcp_file)
                    if loaded:
                        return loaded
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

        mcp_file = os.path.join(search_path, MCP_CONFIG_FILENAME)
        if os.path.exists(mcp_file):
            loaded = _load_mcp_file(mcp_file)
            if loaded:
                return loaded

    logger.info(f"未找到 MCP 配置文件，搜索起点: {cwd}")
    if mcp_servers:
        logger.info(
            f"自动加载 MCP 配置 - cwd: {cwd}, servers: {list(mcp_servers.keys())}"
        )
    return mcp_servers


def load_mcp_config(cwd: str) -> Dict[str, Any]:
    all_mcp_servers = {}
    # 加载公共的目录
    all_mcp_servers.update(_load_mcp_config(settings.COMMON_MCP_PATH))

    # 按目录寻找项目级别的mcp
    all_mcp_servers.update(_load_mcp_config(cwd))
    return all_mcp_servers


def _load_mcp_file(mcp_file: str) -> Dict[str, Any]:
    """
    加载单个 MCP 配置文件

    Args:
        mcp_file: MCP 配置文件路径

    Returns:
        MCP 服务器配置字典，加载失败返回空字典
    """
    try:
        with open(mcp_file, "r", encoding="utf-8") as f:
            config = json.load(f)

        servers = config.get("mcpServers", {})
        if servers:
            logger.info(
                f"从 {mcp_file} 加载了 {len(servers)} 个 MCP 服务器配置: {list(servers.keys())}"
            )
            return servers
    except json.JSONDecodeError as e:
        logger.warning(f"解析 MCP 配置文件失败 {mcp_file}: {e}")
    except Exception as e:
        logger.error(f"读取 MCP 配置文件失败 {mcp_file}: {e}", exc_info=True)

    return {}


def get_mcp_server_names(cwd: str) -> List[str]:
    """
    获取配置的 MCP 服务器名称列表

    Args:
        cwd: 工作目录路径

    Returns:
        MCP 服务器名称列表
    """
    mcp_servers = load_mcp_config(cwd)
    return list(mcp_servers.keys())


def get_mcp_server_config(cwd: str, server_name: str) -> Dict[str, Any]:
    """
    获取指定 MCP 服务器的配置

    Args:
        cwd: 工作目录路径
        server_name: 服务器名称

    Returns:
        服务器配置字典，如果不存在则返回空字典
    """
    mcp_servers = load_mcp_config(cwd)
    return mcp_servers.get(server_name, {})
