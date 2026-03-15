"""
飞书文档列表块类型定义
基于类型安全和序列化优先原则
"""

from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union

from pydantic import BaseModel, Field


class AlignType(int, Enum):
    """对齐方式"""

    LEFT = 1
    CENTER = 2
    RIGHT = 3


class SequenceType(str, Enum):
    """序列号类型"""

    START = "1"  # 新列表从1开始
    AUTO = "auto"  # 自动连续编号


class TextElementStyle(BaseModel):
    """文本元素样式"""

    bold: Optional[bool] = False
    italic: Optional[bool] = False
    strikethrough: Optional[bool] = False
    underline: Optional[bool] = False
    inline_code: Optional[bool] = False
    background_color: Optional[str] = None
    text_color: Optional[str] = None
    link: Optional[Dict[str, str]] = None
    comment_ids: Optional[List[str]] = Field(default_factory=list)


class TextRun(BaseModel):
    """文本运行元素"""

    content: str
    text_element_style: Optional[TextElementStyle] = None


class MentionUser(BaseModel):
    """@用户元素"""

    user_id: str


class Equation(BaseModel):
    """数学公式元素"""

    content: str


class MentionDoc(BaseModel):
    """@文档元素"""

    title: str


class InlineFile(BaseModel):
    """内联文件元素"""

    file_name: str


class LinkPreview(BaseModel):
    """链接预览元素"""

    url: str


class Reminder(BaseModel):
    """日期提醒元素"""

    expire_time: str


class TextElement(BaseModel):
    """统一的文本元素模型"""

    text_run: Optional[TextRun] = None
    mention_user: Optional[MentionUser] = None
    equation: Optional[Equation] = None
    mention_doc: Optional[MentionDoc] = None
    file: Optional[InlineFile] = None
    link_preview: Optional[LinkPreview] = None
    reminder: Optional[Reminder] = None

    class Config:
        extra = "allow"  # 允许未定义字段


class BulletStyle(BaseModel):
    """无序列表样式"""

    align: Optional[AlignType] = AlignType.LEFT
    folded: Optional[bool] = False


class OrderedStyle(BaseModel):
    """有序列表样式"""

    align: Optional[AlignType] = AlignType.LEFT
    folded: Optional[bool] = False
    sequence: Optional[Union[SequenceType, str]] = (
        SequenceType.START
    )  # 支持 "1", "auto", 或具体数字


class BulletData(BaseModel):
    """无序列表数据"""

    elements: List[TextElement]
    style: Optional[BulletStyle] = Field(default_factory=BulletStyle)


class OrderedData(BaseModel):
    """有序列表数据"""

    elements: List[TextElement]
    style: Optional[OrderedStyle] = Field(default_factory=OrderedStyle)


class BulletListBlock(BaseModel):
    """无序列表块"""

    block_id: str
    block_type: int = 12
    parent_id: Optional[str] = None
    children: Optional[List[str]] = Field(default_factory=list)
    bullet: BulletData


class OrderedListBlock(BaseModel):
    """有序列表块"""

    block_id: str
    block_type: int = 13
    parent_id: Optional[str] = None
    children: Optional[List[str]] = Field(default_factory=list)
    ordered: OrderedData


# 统一的列表块类型
ListBlock = Union[BulletListBlock, OrderedListBlock]


class ListParseContext(BaseModel):
    """列表解析上下文"""

    block_id: str
    block_type: int
    parent_id: Optional[str] = None
    nested_level: int = 0
    sibling_position: int = 0
    sibling_count: int = 0
    is_mixed_list: bool = False
    hierarchy: List[Tuple[str, int]] = Field(default_factory=list)


class ListParseResult(BaseModel):
    """列表解析结果"""

    block_id: str
    success: bool
    markdown_content: str
    indent_level: int = 0
    list_marker: str = ""
    error_message: str = ""
    context: Optional[ListParseContext] = None
