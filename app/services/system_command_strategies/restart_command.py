"""Restart command strategy."""

import os
import signal
import subprocess
import sys

from app.client.lark_http_api import send_text_message
from app.config import settings
from app.services.system_command_strategies.base_command import (
    BaseSystemCommandStrategy,
    CommandResult,
    SystemCommandContext,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


class RestartCommandStrategy(BaseSystemCommandStrategy):
    """Strategy for handling /restart command.

    Restart the service by spawning a new process and exiting the current one.
    Only authorized users can execute this command.
    """

    @property
    def command_name(self) -> str:
        return "/restart"

    @property
    def description(self) -> str:
        return "重启服务进程（仅授权用户）"

    async def execute(self, context: SystemCommandContext) -> CommandResult:
        """Execute the restart command."""
        # 1. 权限验证（检查是否在授权用户列表中）
        if settings.ENABLE_USER_WHITELIST:
            if context.user_id not in settings.ALLOWED_USERS:
                return CommandResult(success=False, error="你没有权限执行此操作")

        try:
            logger.info(
                "Service restart requested",
                extra={"user_id": context.user_id, "chat_id": context.chat_id},
            )

            # 2. 启动新服务进程
            logger.info("Starting new service process...")
            new_process = subprocess.Popen(
                [sys.executable, "run.py"],
                cwd=os.getcwd(),
            )

            logger.info(f"New process started with PID: {new_process.pid}")

            # 3. 发送重启通知
            await self._send_restart_notification(context.chat_id, new_process.pid)

            # 4. 延迟退出，给新进程一些启动时间
            import asyncio

            await asyncio.sleep(1)

            # 5. 优雅退出当前进程
            logger.info("Exiting current process...")
            os.kill(os.getpid(), signal.SIGTERM)

            # 这个返回可能不会被执行到（进程已经退出）
            return CommandResult(
                success=True,
                message=f"服务正在重启（新进程 PID: {new_process.pid}）",
                data={"new_pid": new_process.pid},
            )

        except Exception as e:
            logger.error(f"Failed to restart service: {e}", exc_info=True)
            return CommandResult(success=False, error=f"重启失败: {str(e)}")

    async def _send_restart_notification(self, chat_id: str, new_pid: int):
        """发送重启通知"""
        try:
            await send_text_message(
                chat_id,
                f"🔄 服务正在重启...\n新进程 PID: {new_pid}\n预计 5-10 秒后恢复服务",
            )
        except Exception as e:
            logger.error(f"Failed to send restart notification: {e}")
