"""
飞书文档块类型模型定义
基于类型安全和序列化优先原则
"""

from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field, validator


class TextAlign(int, Enum):
    """对齐方式"""

    LEFT = 1
    CENTER = 2
    RIGHT = 3


class IndentLevel(str, Enum):
    """缩进级别"""

    NO_INDENT = "NoIndent"
    ONE_LEVEL_INDENT = "OneLevelIndent"


class TextElementStyle(BaseModel):
    """文本元素样式 - 严格匹配飞书API"""

    bold: Optional[bool] = False
    italic: Optional[bool] = False
    strikethrough: Optional[bool] = False
    underline: Optional[bool] = False
    inline_code: Optional[bool] = False
    background_color: Optional[int] = Field(None, ge=1, le=15)
    text_color: Optional[int] = Field(None, ge=1, le=7)
    link: Optional[Dict[str, str]] = None
    comment_ids: Optional[List[str]] = Field(default_factory=list)


class TextRun(BaseModel):
    """普通文本运行元素"""

    content: str
    text_element_style: Optional[TextElementStyle] = None


class MentionUser(BaseModel):
    """@用户元素"""

    user_id: str
    text_element_style: Optional[TextElementStyle] = None


class MentionDoc(BaseModel):
    """@文档元素"""

    title: str
    token: str
    url: str
    obj_type: int


class Equation(BaseModel):
    """数学公式元素"""

    content: str
    text_element_style: Optional[TextElementStyle] = None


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
    """统一的文本元素模型 - 使用严格类型校验"""

    text_run: Optional[TextRun] = None
    mention_user: Optional[MentionUser] = None
    mention_doc: Optional[MentionDoc] = None
    equation: Optional[Equation] = None
    file: Optional[InlineFile] = None
    link_preview: Optional[LinkPreview] = None
    reminder: Optional[Reminder] = None

    class Config:
        extra = "forbid"  # 严格模式，禁止额外字段

    @validator("*", pre=True)
    def validate_single_element(cls, v, values):
        """确保只有一个元素类型被设置"""
        # 计算已设置的字段数
        set_fields = sum(
            1 for field_value in values.values() if field_value is not None
        )
        if set_fields > 0 and v is not None:
            raise ValueError("文本元素只能包含一种类型")
        return v


class TextStyle(BaseModel):
    """文本块样式"""

    align: Optional[TextAlign] = TextAlign.LEFT
    folded: Optional[bool] = False
    indentation_level: Optional[IndentLevel] = IndentLevel.NO_INDENT


class TextBlockData(BaseModel):
    """基础文本块数据"""

    elements: List[TextElement] = Field(..., description="文本元素列表")
    style: Optional[TextStyle] = None


class HighlightColors(BaseModel):
    """高亮块颜色配置"""

    background_color: int = Field(..., ge=1, le=15)
    border_color: int = Field(..., ge=1, le=15)


class HighlightBlockData(BaseModel):
    """高亮块数据"""

    callout: HighlightColors
    emoji_id: str = Field(..., description="emoji图标ID")


class CodeLanguage(int, Enum):
    """编程语言枚举 - 基于飞书API"""

    PLAIN_TEXT = 1
    ABAP = 2
    ADA = 3
    APACHE = 4
    APEX = 5
    ASSEMBLY_LANGUAGE = 6
    BASH = 7
    CSHARP = 8
    CPP = 9
    C = 10
    COBOL = 11
    CSS = 12
    COFFEESCRIPT = 13
    D = 14
    DART = 15
    DELPHI = 16
    DJANGO = 17
    DOCKERFILE = 18
    ERLANG = 19
    FORTRAN = 20
    FOXPRO = 21
    GO = 22
    GROOVY = 23
    HTML = 24
    HTMLBARS = 25
    HTTP = 26
    HASKELL = 27
    JSON = 28
    JAVA = 29
    JAVASCRIPT = 30
    JULIA = 31
    KOTLIN = 32
    LATEX = 33
    LISP = 34
    LOGO = 35
    LUA = 36
    MATLAB = 37
    MAKEFILE = 38
    MARKDOWN = 39
    NGINX = 40
    OBJECTIVE_C = 41
    OPENEDGEABL = 42
    PHP = 43
    PERL = 44
    POSTSCRIPT = 45
    POWERSHELL = 46
    PROLOG = 47
    PROTOBUF = 48
    PYTHON = 49
    R = 50
    RPG = 51
    RUBY = 52
    RUST = 53
    SAS = 54
    SCSS = 55
    SQL = 56
    SCALA = 57
    SCHEME = 58
    SCRATCH = 59
    SHELL = 60
    SWIFT = 61
    THRIFT = 62
    TYPESCRIPT = 63
    VBSCRIPT = 64
    VISUAL_BASIC = 65
    XML = 66
    YAML = 67
    CMAKE = 68
    DIFF = 69
    GHERKIN = 70
    GRAPHQL = 71
    OPENGL_SHADING_LANGUAGE = 72
    PROPERTIES = 73
    SOLIDITY = 74
    TOML = 75


class CodeStyle(BaseModel):
    """代码块样式"""

    language: CodeLanguage = CodeLanguage.PLAIN_TEXT
    wrap: Optional[bool] = False


class CodeBlockData(BaseModel):
    """代码块数据"""

    elements: List[TextElement] = Field(..., description="代码内容元素")
    style: Optional[CodeStyle] = None


# 统一的块模型
class DocumentBlock(BaseModel):
    """文档块基础模型"""

    block_id: str
    block_type: int
    parent_id: Optional[str] = None
    children: Optional[List[str]] = Field(default_factory=list)

    # 块特定数据 - 可选，根据块类型设置
    text: Optional[TextBlockData] = None
    callout: Optional[HighlightBlockData] = None
    code: Optional[CodeBlockData] = None

    class Config:
        extra = "forbid"  # 严格模式，禁止额外字段

    @validator("text", "callout", "code")
    def validate_block_data(cls, v, values):
        """确保块数据与块类型匹配"""
        block_type = values.get("block_type")
        if (
            block_type == 2
            and v is not None
            and "text" not in str(cls.__fields__["text"])
        ):
            raise ValueError("文本块必须包含text字段")
        if (
            block_type == 19
            and v is not None
            and "callout" not in str(cls.__fields__["callout"])
        ):
            raise ValueError("高亮块必须包含callout字段")
        if (
            block_type == 14
            and v is not None
            and "code" not in str(cls.__fields__["code"])
        ):
            raise ValueError("代码块必须包含code字段")
        return v


# 响应模型
class BlockParseResponse(BaseModel):
    """块解析响应"""

    block_id: str
    block_type: int
    success: bool
    markdown_content: Optional[str] = None
    error_message: Optional[str] = None
    children: Optional[List[str]] = Field(default_factory=list)
