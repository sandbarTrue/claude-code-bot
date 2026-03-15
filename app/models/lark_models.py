from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

# from app.client.lark_http_api import download_resource
from app.models.lark_doc_models import DocumentType


class ResourceType(Enum):
    file = "file"
    image = "image"


class MessageType(str, Enum):
    """消息类型枚举"""

    TEXT = "text"
    RICH_TEXT = "post"
    FILE = "file"
    IMAGE = "image"


class ChatType(str, Enum):
    """会话类型枚举"""

    P2P = "p2p"  # 个人对个人
    GROUP = "group"  # 群组聊天


class Style(str, Enum):
    bold = "bold"
    italic = "italic"
    underline = "underline"
    strikethrough = "strikethrough"


class BotInfo(BaseModel):
    bot_name: str = Field(..., description="机器人名称")
    open_id: str = Field(..., description="机器人的open_id")


class UserType(Enum):
    user = "user"
    bot = "bot"


class MessageMention(BaseModel):
    user_type: UserType = Field(..., description="用户类型")
    key: str = Field(..., description="@key")
    name: str = Field(..., description="名称")
    open_id: str = Field(..., description="用户ID")


class LarkMessage(BaseModel):
    """飞书消息模型"""

    message_id: str = Field(..., description="消息ID")
    chat_id: str = Field(..., description="会话ID")
    user_id: str = Field(..., description="用户ID")
    message_type: MessageType = Field(..., description="消息类型")
    content_json_str: str = Field(..., description="消息内容")
    chat_type: Optional[ChatType] = Field(None, description="会话类型")
    mentions: Optional[List[MessageMention]] = Field(
        None, description="艾特的用户ID列表"
    )


class MessageBlockRender(BaseModel, ABC):

    #  获取替换前的原始文本
    @abstractmethod
    def origin_text(self) -> str:
        pass

    #  获取替换后的文本
    @abstractmethod
    def render_text(self) -> str:
        pass


#  飞书文档链接
class LarkDocumentLink(MessageBlockRender):
    """飞书文档链接模型"""

    url: str = Field(..., description="原始URL地址")
    doc_token: str = Field(..., description="文档token")
    doc_type: DocumentType = Field(..., description="文档类型")
    title: Optional[str] = Field(None, description="文档标题")
    detected_at: datetime = Field(default_factory=datetime.now, description="检测时间")

    #  获取替换前的原始文本
    @abstractmethod
    def origin_text(self) -> str:
        return self.url

    #  获取替换后的文本
    @abstractmethod
    def render_text(self) -> str:
        # todo 飞书文档解析成文件存储，存储之后把文件的路径放在这。
        return


#  飞书消息中的资源文件
class LarkResource(MessageBlockRender):

    message_id: str = Field(..., description="消息ID")
    resource_key: str = Field(..., description="资源键值")
    resource_name: str = Field(..., description="资源名称")
    resource_type: ResourceType = Field(..., description="资源类型")

    #  获取替换前的原始文本
    @abstractmethod
    async def origin_text(self) -> str:
        return self.resource_key

    #  获取替换后的文本
    @abstractmethod
    async def render_text(self) -> str:
        pass
        # todo 文件存储，存储之后把文件的路径放在这。

        # 下载文件，获取真实文件名
        # file_data, response_file_name = download_resource(self.message_id, self.resource_key)

    # @消息


class Mention(MessageBlockRender):
    user_id: Optional[str] = Field(..., description="用户ID")
    user_name: Optional[str] = Field(..., description="用户名")
    style: Style = Field(..., description="样式")


class ParseMetaData(BaseModel):

    #  原始内容相关
    empty: bool = Field(default=False, description="是否为空消息")
    original_length: int = Field(default=0, description="原始文本长度")
    cleaned_length: int = Field(default=0, description="清理后的文本长度")

    #  mention 相关
    mentions: Optional[List[Mention]] = Field(
        default_factory=list, description="提及用户列表"
    )

    # 文档链接
    document_links: Optional[List[LarkDocumentLink]] = Field(
        default_factory=list, description="文档链接列表"
    )

    # image key
    resource_keys: Optional[list[LarkResource]] = Field(
        default_factory=list, description="资源键值列表"
    )


class BlockTag(Enum):
    text = "text"
    a = "a"
    img = "img"
    code_block = "code_block"
    #  分割线
    hr = "hr"

    # 暂不支持
    media = "media"
    at = "at"
    emotion = "emotion"
    audio = "audio"
    sticker = "sticker"


class LarkPostMessageBlock(BaseModel):
    tag: str = Field(..., description="块标签")

    style: Optional[List[Style]] = Field(None, description="样式")

    # text / code_block / a
    text: Optional[str] = Field(None, description="文本内容")

    # a
    href: Optional[str] = Field(None, description="链接URL")

    # img / media
    image_key: Optional[str] = Field(None, description="图片键值")

    # file / media
    file_key: Optional[str] = Field(None, description="文件键值")
    file_name: Optional[str] = Field(None, description="文件名")

    # at
    user_name: Optional[str] = Field(None, description="提及用户名")

    # emoji
    emoji_type: Optional[str] = Field(None, description="emoji类型")

    # code_block
    language: Optional[str] = Field(None, description="代码块语言")


class LarkFileMessage(BaseModel):
    file_key: str = Field(..., description="文件键值")
    file_name: Optional[str] = Field(None, description="文件名")


class LarkTextMessage(BaseModel):
    text: str = Field(..., description="文本内容")


class LarkImageMessage(BaseModel):
    image_key: str = Field(..., description="图片键值")


class LarkPostMessage(BaseModel):
    title: Optional[str] = Field(..., description="标题")
    content: List[List[LarkPostMessageBlock]] = Field(
        default_factory=list, description="内容"
    )


class ParsedMessage(BaseModel):
    parse_success: bool = Field(default=False, description="是否解析成功")
    error_message: Optional[str] = Field(None, description="解析错误信息")
    row_text: Optional[str] = Field(None, description="原始文本")
    render_text: Optional[str] = Field(None, description="渲染之后的内容")
