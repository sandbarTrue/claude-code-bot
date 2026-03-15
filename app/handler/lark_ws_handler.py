import asyncio

import lark_oapi as lark
from lark_oapi.event.callback.model.p2_card_action_trigger import (
    P2CardActionTrigger,
    P2CardActionTriggerResponse,
)

from app.client.lark_http_api import lark_http_client, send_text_message
from app.config import settings
from app.models.lark_models import (
    ChatType,
    LarkMessage,
    Mention,
    MessageMention,
    MessageType,
    UserType,
)
from app.services.message_service import message_service
from app.services.session_manager import context_variable
from app.utils.logger import get_logger
from app.utils.utils import is_allowed_user

logger = get_logger(__name__)


def handle_message_receive(data: lark.im.v1.P2ImMessageReceiveV1):
    """处理接收到的消息 - 支持多种消息类型"""
    try:
        # 提取关键信息
        user_id = data.event.sender.sender_id.open_id
        chat_id = data.event.message.chat_id
        message_id = data.event.message.message_id
        message_type = data.event.message.message_type  # 获取消息类型
        chat_type = data.event.message.chat_type  # 获取会话类型
        mentions = data.event.message.mentions  # 获取艾特信息
        logger.info(f"mentions {lark.JSON.marshal(mentions)}")

        # 检查用户是否在白名单中
        # 期望行为：
        # - 私聊：未授权用户直接提示“无权限”
        # - 群聊：仅当用户 @ 到机器人时才提示“无权限”，否则静默忽略
        if not is_allowed_user(user_id):
            logger.warning(f"拒绝未授权用户的消息 - User: {user_id}")

            is_group_chat = ChatType(chat_type) == ChatType.GROUP if chat_type else False
            if not is_group_chat:
                send_text_message(chat_id, "❌ 您没有权限使用此机器人")
                return

            # 群聊：只有在 @ 到机器人时才提示无权限
            if mentions:
                try:
                    from app.client.bot_info_provider import bot_info_provider

                    bot_info = asyncio.run(bot_info_provider.get_bot_info())
                except RuntimeError:
                    # 事件循环可能已在运行（例如 ASGI/某些回调线程复用 loop）
                    # 为避免在群聊里误报，这里退化为不提示（静默忽略）
                    bot_info = None
                except Exception:
                    bot_info = None

                if bot_info:
                    for mention in mentions:
                        if mention.id and mention.id.open_id and mention.id.open_id == bot_info.open_id:
                            send_text_message(chat_id, "❌ 您没有权限使用此机器人")
                            return

            # 未 @ 机器人：静默忽略
            return

        # 获取原始消息内容
        raw_content = data.event.message.content
        logger.info(
            f"原始消息内容: {raw_content}, 消息类型: {message_type}, 会话类型: {chat_type}"
        )

        # 提取艾特的用户ID列表
        mentioned_user_ids = []
        if mentions:
            for mention in mentions:
                if mention.id and mention.id.open_id:
                    user_type = UserType.bot
                    if mention.id.user_id:
                        user_type = UserType.user
                    mentioned_user_ids.append(
                        MessageMention(
                            key=mention.key,
                            name=mention.name,
                            user_type=user_type,
                            open_id=mention.id.open_id,
                        )
                    )

        # 创建消息模型（包含完整原始内容）
        feishu_message = LarkMessage(
            message_id=message_id,
            chat_id=chat_id,
            user_id=user_id,
            message_type=MessageType(message_type),
            content_json_str=raw_content,
            chat_type=ChatType(chat_type) if chat_type else None,
            mentions=mentioned_user_ids,
        )

        logger.info(
            f"收到消息 - User: {user_id}, Chat: {chat_id}, Type: {message_type}, ChatType: {chat_type}"
        )
        asyncio.create_task(message_service.process_user_message(feishu_message))

    except Exception as e:
        logger.error(f"处理消息接收事件失败: {e}", exc_info=True)
        if "chat_id" in locals():
            lark_http_client.send_text_message(
                chat_id, "❌ 处理消息时出现错误，请稍后重试"
            )


def handle_card_action(data: P2CardActionTrigger) -> P2CardActionTriggerResponse:
    """处理卡片交互事件 - 优化为快速响应"""
    try:
        user_id = data.event.operator.open_id
        chat_id = data.event.context.open_chat_id
        if user_id not in settings.ALLOWED_USERS:
            return P2CardActionTriggerResponse(
                {"toast": {"type": "error", "content": "无权操作"}}
            )

        context_variable.set(user_id, chat_id)

        # 异步处理用户交互（立即返回，后台处理）
        asyncio.create_task(
            message_service.process_card_action(chat_id, data.event.action)
        )

        # 立即返回成功响应
        response = {"toast": {"type": "success", "content": "操作已收到，正在处理..."}}

        return P2CardActionTriggerResponse(response)

    except Exception as e:
        logger.error(f"处理卡片交互事件失败: {e}", exc_info=True)
        response = {"toast": {"type": "error", "content": "处理失败，请稍后重试"}}
        return P2CardActionTriggerResponse(response)
