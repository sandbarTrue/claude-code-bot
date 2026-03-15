from typing import Awaitable, Callable, Dict, List

from lark_oapi.api.docx.v1 import Block
from pydantic import BaseModel, Field


class BlockParseResult(BaseModel):
    block_id: str = Field(..., description="block id")
    success: bool = Field(..., description="是否成功")
    markdown_str: str = Field(
        ...,
        description="markdown 字符串, 无论解析是否成功都需要设置这个字段，会使用这个内容进行markdown语法的渲染",
    )
    error_message: str = Field(..., description="错误消息，给系统使用")


class ParseContext(BaseModel):
    """解析上下文，包含所有块和子块解析结果"""

    model_config = {"arbitrary_types_allowed": True}

    all_blocks: Dict[str, Block]
    children_results: List[BlockParseResult]


BlockParser = Callable[[Block, ParseContext], Awaitable[BlockParseResult]]
