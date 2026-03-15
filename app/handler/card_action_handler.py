import os

from app.client.agent_client_facade import agent_client
from app.client.lark_http_api import send_text_message
from app.utils.logger import get_logger

logger = get_logger(__name__)


def _validate_directory_path(path: str) -> bool:
    """验证目录路径的合法性和安全性"""
    try:
        # 检查路径是否存在且是目录
        if not os.path.exists(path) or not os.path.isdir(path):
            return False

        # 检查是否有读取权限
        if not os.access(path, os.R_OK):
            return False

        # 防止路径遍历攻击
        real_path = os.path.realpath(path)

        # 禁止访问系统敏感目录
        forbidden_paths = ["/etc", "/root", "/proc", "/sys", "/dev"]
        for forbidden in forbidden_paths:
            if real_path.startswith(forbidden):
                return False

        return True
    except Exception:
        return False


async def _handle_add_to_workspace(chat_id: str, path: str, user_id: str):
    """处理添加到工作空间动作"""
    try:

        # 验证路径安全性
        if not _validate_directory_path(path):
            send_text_message(chat_id, f"❌ 目录路径无效或没有权限: {path}")
            return

            # 更新客户端add_dirs设置
        from app.client.agent_client.models import WorkspaceDirsDelta

        result = await agent_client.update_workspace(
            chat_id, add_dirs_delta=WorkspaceDirsDelta(add=[path])
        )
        success = bool(result and result.recreated)

        if success:
            send_text_message(chat_id, f"✅ 目录已添加到工作空间: {path}")
        else:
            send_text_message(chat_id, f"❌ 更新客户端失败: {path}")
    except Exception as e:
        logger.error(f"添加到工作空间失败: {e}", exc_info=True)
        send_text_message(chat_id, f"❌ 添加目录失败: {path}")


async def _handle_remove_from_workspace(chat_id: str, path: str, user_id: str):
    """处理从工作空间移除动作"""
    try:
        # 更新客户端add_dirs设置
        from app.client.agent_client.models import WorkspaceDirsDelta

        result = await agent_client.update_workspace(
            chat_id, add_dirs_delta=WorkspaceDirsDelta(remove=[path])
        )
        success = bool(result and result.recreated)
        if success:
            send_text_message(chat_id, f"✅ 目录已从工作空间移除: {path}")
        else:
            send_text_message(chat_id, f"❌ 更新客户端失败: {path}")

    except Exception as e:
        logger.error(f"从工作空间移除失败: {e}", exc_info=True)
        send_text_message(chat_id, f"❌ 移除目录失败: {path}")
