#!/usr/bin/env python3
"""飞书机器人消息测试工具

一键测试飞书机器人功能,绕过WebSocket连接,直接测试消息处理逻辑。

用法:
    # 单条消息测试
    python scripts/test_message_cli.py "测试消息内容"

    # 交互模式
    python scripts/test_message_cli.py --interactive

    # 指定用户和会话
    python scripts/test_message_cli.py "测试" --user-id ou_xxx --chat-id oc_xxx

    # 详细日志
    python scripts/test_message_cli.py "测试" --verbose
"""

import argparse
import asyncio
import sys
from pathlib import Path
from typing import Optional

# 添加项目路径到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.config import settings
from app.models.lark_models import ChatType, MessageType
from app.services.message_service import message_service
from app.utils.logger import get_logger
from tests.utils.mock_lark_message import create_mock_lark_message

logger = get_logger(__name__)


async def send_test_message(
    text: str,
    user_id: str,
    chat_id: str,
    message_type: MessageType = MessageType.TEXT,
    chat_type: ChatType = ChatType.P2P,
) -> None:
    """发送测试消息

    创建Mock消息并调用真实的消息处理逻辑。

    Args:
        text: 消息内容
        user_id: 用户ID
        chat_id: 会话ID
        message_type: 消息类型
        chat_type: 会话类型
    """
    try:
        logger.info(f"📤 发送测试消息")
        logger.info(f"   用户ID: {user_id}")
        logger.info(f"   会话ID: {chat_id}")
        logger.info(f"   消息类型: {message_type.value}")
        logger.info(f"   会话类型: {chat_type.value}")
        logger.info(f"   消息内容: {text}")

        # 创建Mock消息
        mock_message = create_mock_lark_message(
            text=text,
            user_id=user_id,
            chat_id=chat_id,
            message_type=message_type,
            chat_type=chat_type,
        )

        # 调用真实的消息处理逻辑
        await message_service.process_user_message(mock_message)

        # 等待异步任务完成
        await asyncio.sleep(0.5)

        logger.info("✅ 测试消息处理完成")

    except Exception as e:
        logger.error(f"❌ 测试消息处理失败: {e}", exc_info=True)


async def interactive_mode(user_id: str, chat_id: str) -> None:
    """交互式测试模式

    支持连续输入多条消息进行测试,输入'quit'或'exit'退出。

    Args:
        user_id: 用户ID
        chat_id: 会话ID
    """
    logger.info("🔄 进入交互模式")
    logger.info(f"   用户ID: {user_id}")
    logger.info(f"   会话ID: {chat_id}")
    logger.info("💡 输入 'quit'、'exit' 或 'q' 退出交互模式")
    logger.info("━" * 60)

    while True:
        try:
            # 读取用户输入
            text = input(f"\n[{user_id[:8]}...] > ").strip()

            # 退出命令
            if text.lower() in ("quit", "exit", "q"):
                logger.info("👋 退出交互模式")
                break

            # 跳过空输入
            if not text:
                continue

            # 发送消息
            await send_test_message(
                text=text,
                user_id=user_id,
                chat_id=chat_id,
            )

        except KeyboardInterrupt:
            logger.info("\n👋 收到中断信号,退出交互模式")
            break
        except EOFError:
            logger.info("\n👋 收到EOF,退出交互模式")
            break
        except Exception as e:
            logger.error(f"❌ 处理失败: {e}")


def main():
    """主入口函数"""
    parser = argparse.ArgumentParser(
        description="飞书机器人消息测试工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s "测试消息"                           # 发送单条消息
  %(prog)s --interactive                       # 进入交互模式
  %(prog)s "/status" --user-id ou_xxx          # 指定用户ID，默认使用ALLOWED_USERS的第一个
  %(prog)s "测试" --chat-id oc_xxx             # 指定会话ID，默认使用DEV_CHAT_ID
  %(prog)s "测试" --verbose                    # 显示详细日志
        """,
    )

    parser.add_argument(
        "message",
        nargs="?",
        help="要发送的消息内容（非交互模式下必需）",
    )
    parser.add_argument(
        "--user-id",
        default=settings.ALLOWED_USERS[0] if settings.ALLOWED_USERS else "ou_test",
        help="用户ID（默认使用白名单第一个用户）",
    )
    parser.add_argument(
        "--chat-id",
        default=settings.DEV_CHAT_ID if settings.DEV_CHAT_ID else "",
        help="会话ID",
    )
    parser.add_argument(
        "--chat-type",
        default="p2p",
        choices=["p2p", "group"],
        help="会话类型（默认: p2p）",
    )
    parser.add_argument(
        "--interactive",
        "-i",
        action="store_true",
        help="交互式模式，支持连续输入消息",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="显示详细日志",
    )

    args = parser.parse_args()

    # 设置日志级别
    if args.verbose:
        settings.LOG_LEVEL = "DEBUG"

    # 验证用户白名单
    if args.user_id not in settings.ALLOWED_USERS:
        logger.warning(f"⚠️  用户 {args.user_id} 不在白名单中")
        logger.info(f"📋 白名单用户: {settings.ALLOWED_USERS}")
        logger.info("💡 测试可能会失败,请检查配置")

    # 解析会话类型
    chat_type = ChatType.P2P if args.chat_type == "p2p" else ChatType.GROUP

    # 根据模式执行
    if args.interactive:
        # 交互模式
        asyncio.run(interactive_mode(args.user_id, args.chat_id))
    elif args.message:
        # 单条消息模式
        asyncio.run(
            send_test_message(
                text=args.message,
                user_id=args.user_id,
                chat_id=args.chat_id,
                chat_type=chat_type,
            )
        )
    else:
        # 未提供消息或交互模式参数
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
