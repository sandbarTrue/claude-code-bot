"""Confirm rewind action - 执行撤回操作"""

import subprocess
from typing import Tuple

from app.client.agent_client_facade import agent_client
from app.client.lark_http_api import send_text_message
from app.services.card_action_strategies.base_action import (
    BaseCardActionStrategy,
    CardActionContext,
    CardActionResult,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


def _execute_rewind(cwd: str) -> Tuple[bool, str]:
    """执行撤回操作

    Args:
        cwd: Git 仓库工作目录

    Returns:
        (成功状态, 消息)
    """
    try:
        # 1. 撤回已暂存的变更（重置暂存区）
        result = subprocess.run(
            ["git", "reset", "HEAD"],
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=30,
        )
        if result.returncode != 0:
            return False, f"撤回暂存区失败: {result.stderr}"

        # 2. 撤回所有工作目录的变更（强制 checkout）
        result = subprocess.run(
            ["git", "checkout", "--", "."],
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=30,
        )
        if result.returncode != 0:
            return False, f"撤回工作目录失败: {result.stderr}"

        # 3. 删除未跟踪的文件和目录
        result = subprocess.run(
            ["git", "clean", "-fd"], capture_output=True, text=True, cwd=cwd, timeout=30
        )
        if result.returncode != 0:
            return False, f"删除未跟踪文件失败: {result.stderr}"

        return True, "✅ 撤回成功"

    except subprocess.TimeoutExpired:
        return False, "撤回操作超时（30秒）"
    except Exception as e:
        return False, f"撤回操作异常: {str(e)}"


class ConfirmRewindAction(BaseCardActionStrategy):
    """确认撤回动作策略"""

    @property
    def action_type(self) -> str:
        return "confirm_rewind"

    @property
    def description(self) -> str:
        return "确认撤回未提交的 Git 变更"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行确认撤回动作"""
        try:
            chat_id = context.chat_id
            user_id = context.action_data.get("user_id")

            logger.info(
                "用户确认撤回操作", extra={"chat_id": chat_id, "user_id": user_id}
            )

            # 获取当前会话的工作目录
            session = await agent_client.ensure_chat_session(chat_id)
            cwd = str(getattr(session, "cwd", "") or "")

            if not cwd:
                return CardActionResult(
                    success=False,
                    error="无法获取工作目录",
                    message="❌ 无法获取工作目录",
                )

            # 执行撤回操作
            success, message = _execute_rewind(cwd)

            if success:
                # 发送成功消息
                send_text_message(chat_id, message)

                logger.info(
                    "撤回操作成功",
                    extra={"chat_id": chat_id, "user_id": user_id, "cwd": cwd},
                )

                return CardActionResult(
                    success=True, need_send_message=False, message=message  # 已发送消息
                )
            else:
                # 发送失败消息
                send_text_message(chat_id, f"❌ {message}")

                logger.error(f"撤回操作失败 - Chat: {chat_id}, Error: {message}")

                return CardActionResult(
                    success=False, error=message, message=f"❌ {message}"
                )

        except FileNotFoundError:
            logger.error("未找到 git 命令")
            return CardActionResult(
                success=False,
                error="未找到 git 命令",
                message="❌ 未找到 git 命令，请确保已安装 Git",
            )
        except Exception as e:
            logger.error(
                f"确认撤回操作失败 - Chat: {context.chat_id}, Error: {e}", exc_info=True
            )
            return CardActionResult(
                success=False, error=str(e), message=f"❌ 撤回操作失败: {str(e)}"
            )
