#!/usr/bin/env python3
import asyncio
import signal
import sys


# 在导入其他模块之前，先应用 SDK 补丁
from app.utils.sdk_patches import apply_all_patches

apply_all_patches()

import lark_oapi as lark

from app.config import settings
from app.handler.lark_ws_handler import handle_card_action, handle_message_receive
from app.utils.logger import get_logger

logger = get_logger(__name__)


class LarkClaudeBot:
    """飞书Claude机器人主服务"""

    def __init__(self):
        self.ws_client = None
        self.running = False
        self.feishu_client = None
        self.message_service = None
        self._setup_signal_handlers()

    def _setup_signal_handlers(self):
        """设置信号处理器"""
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """信号处理器"""
        logger.info(f"收到信号 {signum}，正在关闭服务...")
        self.running = False
        # 确保WebSocket连接被正确关闭
        if self.ws_client:
            try:
                logger.info("正在关闭WebSocket连接...")
                # 尝试优雅关闭WebSocket连接
                if hasattr(self.ws_client, "stop"):
                    self.ws_client.stop()
            except Exception as e:
                logger.error(f"关闭WebSocket连接时出错: {e}")
        logger.info("服务已关闭")
        sys.exit(0)

    def start(self):
        """启动服务"""
        try:
            logger.info(f"启动 {settings.APP_NAME} v{settings.APP_VERSION}")
            logger.info("服务配置信息:")
            logger.info(f"  - 应用名称: {settings.APP_NAME}")
            logger.info(f"  - 日志级别: {settings.LOG_LEVEL}")
            logger.info(f"  - Claude工作目录: {settings.CLAUDE_AGENT_CWD}")
            logger.info(f"  - Claude权限模式: {settings.CLAUDE_AGENT_PERMISSION_MODE}")

            # 检查必要配置
            if not self._check_configuration():
                logger.error("配置检查失败，服务启动中止", exc_info=True)
                return

            self.running = True

            # 初始化飞书客户端，并注入消息处理器
            logger.info("正在初始化飞书客户端...")
            """设置事件处理器"""
            event_handler = (
                lark.EventDispatcherHandler.builder("", "")
                .register_p2_im_message_receive_v1(handle_message_receive)
                .register_p2_card_action_trigger(handle_card_action)
                .build()
            )
            self.ws_client = lark.ws.Client(
                settings.FEISHU_APP_ID,
                settings.FEISHU_APP_SECRET,
                event_handler=event_handler,
                log_level=lark.LogLevel.INFO,
            )
            self.ws_client.start()

            logger.info("🚀 服务启动成功！")
            logger.info("飞书机器人已就绪，等待用户消息...")
        except Exception as e:
            logger.error(f"服务启动失败: {e}", exc_info=True)
            raise

    def _check_configuration(self) -> bool:
        """检查必要配置"""
        try:
            # 检查飞书配置
            if not settings.FEISHU_APP_ID or not settings.FEISHU_APP_SECRET:
                logger.error(
                    "飞书应用配置缺失: FEISHU_APP_ID 和 FEISHU_APP_SECRET 必须设置",
                    exc_info=True,
                )
                return False

            # 检查Claude配置
            if not settings.ANTHROPIC_AUTH_TOKEN:
                logger.error(
                    "Claude认证配置缺失: ANTHROPIC_AUTH_TOKEN 必须设置", exc_info=True
                )
                return False

            # 检查工作目录
            if not settings.CLAUDE_AGENT_CWD:
                logger.error(
                    "Claude工作目录未设置: CLAUDE_AGENT_CWD 必须设置", exc_info=True
                )
                return False

            return True

        except Exception as e:
            logger.error(f"配置检查异常: {e}", exc_info=True)
            return False


if __name__ == "__main__":
    logger.info("-------------------------开始启动-------------------------")
    bot = LarkClaudeBot()
    bot.start()
