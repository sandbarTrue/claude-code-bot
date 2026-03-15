"""
飞书文档Heading块解析器
支持H1-H9级别的标题解析
"""

from typing import Dict, List

from lark_oapi.api.docx.v1 import Block

from app.biz.lark_doc_parsers.core.annotations import BlockType
from app.biz.lark_doc_parsers.models.lark_doc_enums import BlockTypeEnum
from app.biz.lark_doc_parsers.models.parse_models import BlockParseResult, ParseContext
from app.biz.lark_doc_parsers.parsers.common_element_parse import parse_text_element

# Heading级别映射
HEADING_LEVEL_MAP = {
    3: 1,  # block_type=3 -> H1
    4: 2,  # block_type=4 -> H2
    5: 3,  # block_type=5 -> H3
    6: 4,  # block_type=6 -> H4
    7: 5,  # block_type=7 -> H5
    8: 6,  # block_type=8 -> H6
    9: 7,  # block_type=9 -> H7
    10: 8,  # block_type=10 -> H8
    11: 9,  # block_type=11 -> H9
}


async def heading_parser(block: Block) -> BlockParseResult:
    heading_level = HEADING_LEVEL_MAP[block.block_type]
    heading = getattr(block, f"heading{heading_level}")

    heading_str = ""
    for block_element in heading.elements:
        heading_str += await parse_text_element(block_element)

    if heading_level <= 6:
        markdown_str = "#" * heading_level + " " + heading_str
    else:
        markdown_str = "#" * 6 + " " + heading_str
    return BlockParseResult(
        success=True,
        block_id=block.block_id,
        markdown_str=markdown_str,
        error_message="",
    )


@BlockType(block_type=BlockTypeEnum.H1.id, description="一级标题")
async def parse_heading1(block: Block, parse_context: ParseContext) -> BlockParseResult:
    return await heading_parser(block)


@BlockType(block_type=BlockTypeEnum.H2.id, description="二级标题")
async def parse_heading1(block: Block, parse_context: ParseContext) -> BlockParseResult:
    return await heading_parser(block)


@BlockType(block_type=BlockTypeEnum.H3.id, description="三级标题")
async def parse_heading1(block: Block, parse_context: ParseContext) -> BlockParseResult:
    return await heading_parser(block)


@BlockType(block_type=BlockTypeEnum.H4.id, description="四级标题")
async def parse_heading1(block: Block, parse_context: ParseContext) -> BlockParseResult:
    return await heading_parser(block)


@BlockType(block_type=BlockTypeEnum.H5.id, description="五级标题")
async def parse_heading1(block: Block, parse_context: ParseContext) -> BlockParseResult:
    return await heading_parser(block)


@BlockType(block_type=BlockTypeEnum.H6.id, description="六级标题")
async def parse_heading1(block: Block, parse_context: ParseContext) -> BlockParseResult:
    return await heading_parser(block)


@BlockType(block_type=BlockTypeEnum.H7.id, description="七级标题")
async def parse_heading1(block: Block, parse_context: ParseContext) -> BlockParseResult:
    return await heading_parser(block)


@BlockType(block_type=BlockTypeEnum.H8.id, description="八级标题")
async def parse_heading1(block: Block, parse_context: ParseContext) -> BlockParseResult:
    return await heading_parser(block)


@BlockType(block_type=BlockTypeEnum.H9.id, description="九级标题")
async def parse_heading1(block: Block, parse_context: ParseContext) -> BlockParseResult:
    return await heading_parser(block)
