import asyncio
import hashlib
import http.client
import json
import re
import time
from typing import Dict, List, Optional, Tuple, Union

import lark_oapi as lark
from lark_oapi.api.auth.v3 import (
    InternalTenantAccessTokenRequest,
    InternalTenantAccessTokenRequestBody,
)
from lark_oapi.api.board.v1 import (
    ListWhiteboardNodeRequest,
    ListWhiteboardNodeResponse,
    WhiteboardNode,
)
from lark_oapi.api.docx.v1 import (
    Block,
    ListDocumentBlockRequest,
    ListDocumentBlockResponse,
)
from lark_oapi.api.drive.v1 import ListFileCommentRequest, ListFileCommentResponse
from lark_oapi.api.im.v1 import (
    CreateChatRequest,
    CreateChatRequestBody,
    CreateMessageRequest,
    CreateMessageRequestBody,
    GetMessageResourceRequest,
    GetMessageResourceResponse,
    PatchMessageRequest,
    PatchMessageRequestBody,
)
from lark_oapi.api.cardkit.v1 import (
    CreateCardRequest,
    CreateCardRequestBody,
    UpdateCardRequest,
    UpdateCardRequestBody,
)
from lark_oapi.api.cardkit.v1.model.card import Card
from lark_oapi.api.wiki.v2 import GetNodeSpaceRequest, GetNodeSpaceResponse

from app.biz.lark_doc_parsers.models.lark_doc_models import Comment, CommentReply
from app.config import settings
from app.models.lark_doc_models import DocumentType, parse_doc_type
from app.models.lark_models import BotInfo, ResourceType
from app.services.chat_output_notifier import chat_output_notifier
from app.utils.logger import get_logger
from app.utils.lru_cache import LRUCacheTTL, lru_cache
from app.utils.utils import split_long_message

logger = get_logger(__name__)


def _handle_task_exception(task: asyncio.Task):
    """处理 fire-and-forget 任务的异常，防止 'Task exception was never retrieved' 警告"""
    try:
        exc = task.exception()
        if exc:
            logger.error(f"Fire-and-forget task failed: {exc}", exc_info=exc)
    except asyncio.CancelledError:
        pass  # Task was cancelled, not an error

lark_http_client = (
    lark.Client.builder()
    .app_id(settings.FEISHU_APP_ID)
    .app_secret(settings.FEISHU_APP_SECRET)
    .log_level(lark.LogLevel.INFO)
    .build()
)


def get_bot_info() -> Optional[BotInfo]:
    """同步获取 bot 信息（不建议在热路径频繁调用）。

    说明：该函数保留用于兼容；新代码请使用 BotInfoProvider（async + TTL 缓存）。
    """

    # 构造请求对象
    request: InternalTenantAccessTokenRequest = (
        InternalTenantAccessTokenRequest.builder()
        .request_body(
            InternalTenantAccessTokenRequestBody.builder()
            .app_id(app_id=settings.FEISHU_APP_ID)
            .app_secret(app_secret=settings.FEISHU_APP_SECRET)
            .build()
        )
        .build()
    )
    response = lark_http_client.auth.v3.tenant_access_token.internal(request)
    if response.success():
        token = json.loads(response.raw.content)["tenant_access_token"]
    else:
        return None

    conn = http.client.HTTPSConnection("open.feishu.cn")
    payload = ""
    headers = {"Authorization": f"Bearer {token}"}
    conn.request("GET", "/open-apis/bot/v3/info", payload, headers)
    res = conn.getresponse()
    data = res.read()
    json_data = json.loads(data)
    if json_data["code"] == 0:
        return BotInfo(
            bot_name=json_data["bot"]["app_name"], open_id=json_data["bot"]["open_id"]
        )
    return None


async def fetch_bot_info() -> Optional[BotInfo]:
    """将同步 get_bot_info 放到线程池，供 async 调用方使用。"""

    return await asyncio.to_thread(get_bot_info)


def send_text_message(
    chat_id: str, text: str, mention_user_id: str = None, markdown: bool = False
):
    # Any outbound message should advance the chat output epoch so that
    # long-running progress cards can roll when new bot content is sent.
    chat_output_notifier.notify_output(chat_id=chat_id, kind="text")
    task = asyncio.create_task(_send_text_message(chat_id, text, mention_user_id, markdown))
    task.add_done_callback(_handle_task_exception)


def send_interactive_card(chat_id: str, card_message, update_notifier=True):
    """Fire-and-forget 发送交互卡片（兼容旧用法）。"""
    if update_notifier:
        chat_output_notifier.notify_output(chat_id=chat_id, kind="interactive")
    task = asyncio.create_task(_send_interactive_card(chat_id, card_message))
    task.add_done_callback(_handle_task_exception)

async def send_interactive_card_async(chat_id: str, card_message) -> Optional[str]:
    """发送交互卡片并返回 message_id（用于需要后续 update 的场景）。"""

    chat_output_notifier.notify_output(chat_id=chat_id, kind="interactive")
    return await _send_interactive_card(chat_id, card_message, return_message_id=True)

async def update_interactive_card(message_id: str, card_content) -> bool:
    """更新(patch)一条已发送的交互卡片消息。"""
    try:
        request_body = (
            PatchMessageRequestBody.builder()
            .content(json.dumps(card_content))
            .msg_type("interactive")
            .build()
        )
        request = (
            PatchMessageRequest.builder()
            .message_id(message_id)
            .request_body(request_body)
            .build()
        )
        response = lark_http_client.im.v1.message.patch(request)
        if response.success():
            return True
        logger.error(f"交互卡片更新失败 - message_id: {message_id}, Error: {response.msg}")
        return False
    except Exception as e:
        logger.error(f"更新交互卡片异常: {e}", exc_info=True)
        return False


async def create_cardkit_card(*, card_content: dict) -> Optional[str]:
    """创建 CardKit 卡片实体并返回 card_id。

    说明：CardKit 更新接口需要先 create 获取 card_id。
    """
    try:
        logger.info("create_cardkit_card request_body: {}".format(json.dumps(card_content, ensure_ascii=False)))
        request: CreateCardRequest = (
            CreateCardRequest.builder()
            .request_body(
                CreateCardRequestBody.builder()
                .type("card_json")
                .data(json.dumps(card_content, ensure_ascii=False))
                .build()
            )
            .build()
        )

        response = lark_http_client.cardkit.v1.card.create(request)
        if response.success():
            return getattr(getattr(response, "data", None), "card_id", None)

        logger.error(
            "CardKit 卡片创建失败 - code: %s, msg: %s, raw: %s",
            getattr(response, "code", None),
            getattr(response, "msg", None),
            getattr(getattr(response, "raw", None), "content", None),
        )
        return None
    except Exception as e:
        logger.error(f"CardKit 卡片创建异常: {e}", exc_info=True)
        return None


async def update_cardkit_card(
    *, card_id: str, uuid: str, sequence: int, card_content: dict
) -> bool:
    """使用 CardKit v1 对交互卡片进行全量更新（card_id 路径参数 + uuid/sequence body）。"""
    try:
        logger.info("update_cardkit_card request_body: {}".format(json.dumps(card_content, ensure_ascii=False)))
        request: UpdateCardRequest = (
            UpdateCardRequest.builder()
            .card_id(card_id)
            .request_body(
                UpdateCardRequestBody.builder()
                .uuid(uuid)
                .sequence(sequence)
                .card(
                    Card.builder()
                    .type("card_json")
                    .data(json.dumps(card_content, ensure_ascii=False))
                    .build()
                )
                .build()
            )
            .build()
        )

        response = lark_http_client.cardkit.v1.card.update(request)
        if response.success():
            return True

        logger.error(
            "CardKit 卡片更新失败 - card_id: %s, uuid: %s, sequence: %s, code: %s, msg: %s, raw: %s",
            card_id,
            uuid,
            sequence,
            getattr(response, "code", None),
            getattr(response, "msg", None),
            getattr(getattr(response, "raw", None), "content", None),
        )
        return False
    except Exception as e:
        logger.error(f"CardKit 卡片更新异常: {e}", exc_info=True)
        return False


async def _send_single_markdown_message(chat_id: str, markdown: str, mention_id:str = None):
    try:
        if not markdown:
            return True
        if mention_id:
            markdown = f'<at user_id="{mention_id}"> reminder </at> ' + markdown
        message_content = {"zh_cn": {"content": [[{"tag": "md", "text": markdown}]]}}

        # 使用构建器模式创建请求
        request_body = (
            CreateMessageRequestBody.builder()
            .receive_id(chat_id)
            .msg_type("post")
            .content(lark.JSON.marshal(message_content))
            .build()
        )

        request = (
            CreateMessageRequest.builder()
            .request_body(request_body)
            .receive_id_type("chat_id")
            .build()
        )

        # 注意：这里需要使用HTTP客户端调用
        response = lark_http_client.im.v1.message.create(request)

        if response.success():
            logger.info(f"富文本消息发送成功, Chat: {chat_id}")
            return True
        else:
            logger.error(f"富文本消息发送失败 - Chat: {chat_id}, Error: {response.msg}")
            return False

    except Exception as e:
        logger.error(f"发送单条文本消息异常: {e}", exc_info=True)
        return False


async def _send_text_message(
    chat_id: str, text: str, mention_user_id: str = None, markdown: bool = False
) -> bool:
    """发送文本消息"""
    try:
        if markdown:
            return await _send_single_markdown_message(chat_id, text, mention_user_id)

        # 使用智能分割而非简单截断
        if len(text) > settings.MAX_MESSAGE_LENGTH and settings.ENABLE_MESSAGE_SPLIT:
            messages = split_long_message(text, settings.MAX_MESSAGE_LENGTH)
            logger.info(f"消息过长，将分割为 {len(messages)} 条消息发送")

            # 如果消息切片超过限制，直接省略并发送提示
            if len(messages) > settings.MAX_MESSAGE_CHUNKS:
                logger.warning(
                    f"消息切片数量超过{settings.MAX_MESSAGE_CHUNKS}条限制，当前为 {len(messages)} 条，将省略部分内容"
                )
                # 只发送前N条消息，并在最后添加省略提示
                messages = messages[: settings.MAX_MESSAGE_CHUNKS]

                # 分批发送所有消息片段
                for i, message in enumerate(messages):
                    if i > 0:  # 在消息之间添加小延迟，避免触发频率限制
                        await asyncio.sleep(settings.MESSAGE_SPLIT_DELAY)

                    # 为分条消息添加头部和尾部信息
                    formatted_message = message
                    if settings.MESSAGE_SPLIT_HEADER and len(messages) > 1:
                        formatted_message = (
                            f"【第 {i + 1}/{len(messages)} 条】\n{message}"
                        )
                    if i == len(messages) - 1:  # 最后一条消息添加省略提示
                        formatted_message += "\n\n⚠️ 内容过长，部分信息已省略..."
                    elif settings.MESSAGE_SPLIT_FOOTER and len(messages) > 1:
                        formatted_message += (
                            f"\n（未完，还有 {len(messages) - i - 1} 条消息）"
                        )

                    success = await _send_single_text_message(
                        chat_id, formatted_message, mention_user_id
                    )
                    if not success:
                        logger.error(f"分条消息发送失败 - 第 {i + 1} 条")
                        return False
                return True
            else:
                # 正常发送所有消息片段（限制数量或更少）
                for i, message in enumerate(messages):
                    if i > 0:  # 在消息之间添加小延迟，避免触发频率限制
                        await asyncio.sleep(settings.MESSAGE_SPLIT_DELAY)

                    # 为分条消息添加头部和尾部信息
                    formatted_message = message
                    if settings.MESSAGE_SPLIT_HEADER and len(messages) > 1:
                        formatted_message = (
                            f"【第 {i + 1}/{len(messages)} 条】\n{message}"
                        )
                    if (
                        settings.MESSAGE_SPLIT_FOOTER
                        and len(messages) > 1
                        and i < len(messages) - 1
                    ):
                        formatted_message += (
                            f"\n（未完，还有 {len(messages) - i - 1} 条消息）"
                        )

                    success = await _send_single_text_message(
                        chat_id, formatted_message, mention_user_id
                    )
                    if not success:
                        logger.error(f"分条消息发送失败 - 第 {i + 1} 条")
                        return False
                return True
        else:
            # 直接发送或简单截断
            if len(text) > settings.MAX_MESSAGE_LENGTH:
                text = text[: settings.MAX_MESSAGE_LENGTH] + "...\n(消息过长，已截断)"
            return await _send_single_text_message(chat_id, text, mention_user_id)

    except Exception as e:
        logger.error(f"发送文本消息异常: {e}", exc_info=True)
        return False


async def download_resource(
    message_id: str, resource_type: ResourceType, resource_key: str
) -> tuple[Optional[bytes], Optional[str]]:
    try:
        # 构造请求对象
        request: GetMessageResourceRequest = (
            GetMessageResourceRequest.builder()
            .message_id(message_id)
            .type(resource_type.value)
            .file_key(resource_key)
            .build()
        )

        # 发起请求
        response: GetMessageResourceResponse = (
            lark_http_client.im.v1.message_resource.get(request)
        )

        if response.code == 0:
            # 成功获取资源数据
            file_data = response.file.read()
            content_type = response.raw.headers.get("Content-Type", "/").split("/")[1]

            actual_filename = (
                response.file_name or resource_key
            )  # 从响应头获取真实文件名
            logger.info(
                f"下载资源 - resource_key : {actual_filename}, 内容类型: {content_type}"
            )
            logger.info(
                f"资源下载成功 - resource_key : {resource_key}, 文件名: {actual_filename}, 大小: {len(file_data) if file_data else 0} bytes"
            )
            return (
                file_data,
                hashlib.md5(actual_filename.encode()).hexdigest()[:4]
                + "."
                + content_type,
            )
        else:
            logger.error(
                f"资源下载失败 - resource_key: {resource_key}, 错误码: {response.code}, 错误信息: {response.msg}"
            )
            return None, None
    except Exception as e:
        logger.error(
            f"下载资源异常 - message_id: {message_id}, resource_type: {resource_type}, resource_key: {resource_key}, error: {e}",
            exc_info=True,
        )
        return None, None


async def _send_single_text_message(
    chat_id: str, text: str, mention_user_id: str = None, markdown: bool = True
) -> bool:
    """发送单条文本消息（内部方法）"""
    try:
        # 普通文本消息
        message_content = {"text": text}
        # 根据是否有@用户构建不同的消息内容
        if mention_user_id:
            # 构建包含@的消息内容 - 使用正确的飞书API格式
            message_content["text"] = (
                message_content["text"]
                + f' <at user_id="{mention_user_id}"> reminder </at>'
            )

        # 使用构建器模式创建请求
        request_body = (
            CreateMessageRequestBody.builder()
            .receive_id(chat_id)
            .msg_type("text")
            .content(json.dumps(message_content))
            .build()
        )

        request = (
            CreateMessageRequest.builder()
            .request_body(request_body)
            .receive_id_type("chat_id")
            .build()
        )

        # 注意：这里需要使用HTTP客户端调用
        response = lark_http_client.im.v1.message.create(request)

        if response.success():
            return True
        else:
            return False

    except Exception as e:
        logger.error(f"发送单条文本消息异常: {e}", exc_info=True)
        return False


async def create_group_chat(
    name: str, user_ids: List[str], description: str = ""
) -> Optional[str]:
    """创建群组聊天"""
    try:
        # 构建请求体
        request_body = (
            CreateChatRequestBody.builder()
            .name(name)
            .user_id_list(user_ids)
            .description(description)
            .build()
        )

        request = CreateChatRequest.builder().request_body(request_body).build()

        # 发送请求
        response = lark_http_client.im.v1.chat.create(request)

        if response.success():
            chat_id = response.data.chat_id
            logger.info(f"群组创建成功 - ChatID: {chat_id}, Name: {name}")
            return chat_id
        else:
            logger.error(f"群组创建失败 - Name: {name}, Error: {response.msg}")
            return None

    except Exception as e:
        logger.error(f"创建群组异常: {e}", exc_info=True)
        return None


async def _send_interactive_card(
    chat_id: str, card_content, *, return_message_id: bool = False
) -> Union[bool, Optional[str]]:
    """发送交互式卡片

    return_message_id=False: 返回 bool（保持兼容）
    return_message_id=True: 返回 message_id 或 None
    """
    try:

        # 使用构建器模式创建请求，使用open_id发送给用户
        request_body = (
            CreateMessageRequestBody.builder()
            .receive_id(chat_id)
            .msg_type("interactive")
            .content(json.dumps(card_content))
            .build()
        )

        request = (
            CreateMessageRequest.builder()
            .request_body(request_body)
            .receive_id_type("chat_id")
            .build()
        )

        response = lark_http_client.im.v1.message.create(request)

        if response.success():
            logger.info(
                f"交互卡片发送成功 - chat_id: {chat_id}, card_content: {json.dumps(card_content,ensure_ascii=False)}"
            )
            if return_message_id:
                return getattr(getattr(response, "data", None), "message_id", None)
            return True
        else:
            logger.error(
                f"交互卡片发送失败 - chat_id: {chat_id}, Error: {response.msg}, card: {json.dumps(card_content, ensure_ascii=False)}"
            )
            if return_message_id:
                return None
            return False

    except Exception as e:
        logger.error(f"发送交互卡片异常: {e}", exc_info=True)
        if return_message_id:
            return None
        return False


def parse_doc_token_from_url(lark_url: str) -> Optional[Tuple[DocumentType, str]]:
    # pass
    """从飞书文档URL中解析文档token"""
    try:
        pattern = r"https?://[^/]+/(docx|wiki)/([^/?]+)"
        match = re.search(pattern, lark_url)

        if match:
            doc_type = match.group(1)
            doc_token = match.group(2)
            return (parse_doc_type(doc_type), doc_token)
    except Exception as e:
        logger.error(f"解析飞书文档token异常: {e}", exc_info=True)
        return None


def trans_wiki_to_doc(wiki_token):
    request: GetNodeSpaceRequest = (
        GetNodeSpaceRequest.builder().token(wiki_token).obj_type("wiki").build()
    )

    # 发起请求
    response: GetNodeSpaceResponse = lark_http_client.wiki.v2.space.get_node(request)
    if not response.success():
        logger.error(f"获取飞书文档内容出错{wiki_token}")
    doc_type = response.data.node.obj_type
    doc_token = response.data.node.obj_token
    return doc_type, doc_token


def fetch_lark_doc_token(dock_type: str, doc_token: str) -> Optional[List[Block]]:
    doc_type = parse_doc_type(dock_type)
    if doc_type == DocumentType.WIKI:
        doc_type, doc_token = trans_wiki_to_doc(doc_token)

    if doc_type != DocumentType.DOCX:
        return None

    return fetch_docx_blocks(doc_token)


def fetch_docx_blocks(doc_token: str) -> Optional[List[Block]]:
    """获取飞书文档的所有文本块"""

    hash_more = True
    page_token = ""
    items = []

    while hash_more:
        # 构造请求对象
        request: ListDocumentBlockRequest = (
            ListDocumentBlockRequest.builder()
            .page_size(500)
            .page_token(page_token)
            .document_id(doc_token)
            .document_revision_id(-1)
            .build()
        )

        # 发起请求
        response: ListDocumentBlockResponse = (
            lark_http_client.docx.v1.document_block.list(request)
        )

        if not response.success():
            logger.error(
                f"获取飞书文档消息块失败 - token : {doc_token}, Error: {response.msg}"
            )
            return None
        hash_more = response.data.has_more
        page_token = response.data.page_token
        items.extend(response.data.items)
    return items


def fetch_lark_doc_blocks(lark_url: str) -> Optional[List[Block]]:
    doc_type, doc_token = parse_doc_token_from_url(lark_url)
    if doc_type not in (DocumentType.DOCX, DocumentType.WIKI):
        logger.error(f"{doc_type}文档类型不支持转换")
        return None

    if doc_type == DocumentType.WIKI:
        doc_type, doc_token = trans_wiki_to_doc(doc_token)
    if doc_type != DocumentType.DOCX:
        return None
    return fetch_docx_blocks(doc_token)


def fetch_lark_whiteboard_nodes(write_board_token: str) -> List[WhiteboardNode]:
    # 构造请求对象
    request: ListWhiteboardNodeRequest = (
        ListWhiteboardNodeRequest.builder().whiteboard_id(write_board_token).build()
    )

    # 发起请求
    response: ListWhiteboardNodeResponse = (
        lark_http_client.board.v1.whiteboard_node.list(request)
    )
    return response.data.nodes


def fetch_document_comments(doc_token: str, doc_type: str) -> List[Comment]:

    if lru_cache.get(doc_token):
        return lru_cache.get(doc_token)

    """获取文档评论列表"""
    try:
        all_comments = []
        page_token = ""
        hash_more = True

        while hash_more:
            # 构造请求对象
            request: ListFileCommentRequest = (
                ListFileCommentRequest.builder()
                .file_token(doc_token)
                .file_type(doc_type)
                .page_size(50)
                .page_token(page_token)
                .build()
            )

            # 发起请求
            response: ListFileCommentResponse = (
                lark_http_client.drive.v1.file_comment.list(request)
            )

            if not response.success():
                logger.warning(
                    f"获取文档评论失败 - token: {doc_token}, Error: {response.msg}"
                )
                return []

            # 提取评论数据
            for comment_data in response.data.items:
                all_comments.append(
                    Comment(
                        comment_id=comment_data.comment_id,
                        reply_lists=[
                            CommentReply(
                                author_id=reply.user_id,
                                replay_content=reply.content,
                                replay_time=time.strftime(
                                    "%Y-%m-%d %H:%M:%S",
                                    time.localtime(reply.create_time),
                                ),
                            )
                            for reply in comment_data.reply_list.replies
                        ],
                    )
                )
            hash_more = response.data.has_more
            page_token = response.data.page_token

        logger.info(f"成功获取 {len(all_comments)} 条评论")
        lru_cache.set(doc_token, all_comments)
        return all_comments

    except Exception as e:
        logger.error(f"获取文档评论异常: {e}", exc_info=True)
        return []
