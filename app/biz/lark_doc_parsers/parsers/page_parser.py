from typing import Dict, List

from lark_oapi.api.docx.v1 import Block

from app.biz.lark_doc_parsers.core.annotations import BlockType
from app.biz.lark_doc_parsers.models.lark_doc_enums import BlockTypeEnum
from app.biz.lark_doc_parsers.models.parse_models import BlockParseResult, ParseContext
from app.biz.lark_doc_parsers.parsers.common_element_parse import parse_text_element


@BlockType(block_type=BlockTypeEnum.PAGE.id, description="页面Page 解析器")
async def page_parse(block: Block, parse_context: ParseContext) -> BlockParseResult:

    page_title = ""
    for element in block.page.elements:
        page_title += await parse_text_element(element)

    page = page_title + "\n"
    for children_result in parse_context.children_results:
        page += children_result.markdown_str + "\n"

    return BlockParseResult(
        block_id=block.block_id, success=True, markdown_str=page, error_message=""
    )
