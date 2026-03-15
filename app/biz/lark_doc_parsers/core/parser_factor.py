import asyncio
import json
from typing import Dict, List

import lark_oapi
from lark_oapi.api.docx.v1 import Block

from app.biz.lark_doc_parsers.core.parser_registry import block_parser_registry
from app.biz.lark_doc_parsers.models.parse_models import BlockParseResult, ParseContext
from app.utils.logger import get_logger

logger = get_logger(__name__)


async def parse_block_with_fallback(
    block: Block,
    parse_context: ParseContext,
) -> BlockParseResult:

    parsers = block_parser_registry.get_chain(block.block_type)
    if block.block_type == 1:
        a = 1
    if not parsers:
        return BlockParseResult(
            block_id=block.block_id,
            success=False,
            markdown_str=f"<该类型 block_type = {block.block_type} 暂不支持 block_values = {lark_oapi.JSON.marshal(block)}/>",
            error_message="",
        )
    last_error: Exception | None = None

    for parser in parsers:
        try:
            return await parser(block, parse_context)
        except Exception as e:
            last_error = e
            logger.warning(
                "Block parser failed, fallback",
                extra={
                    "block_type": block.block_type,
                    "parser": parser.__name__,
                    "error": str(e),
                },
                exc_info=True,
            )

    return BlockParseResult(
        block_id=block.block_id,
        success=False,
        markdown_str=f"<没有解析器解析成功 block_values={lark_oapi.JSON.marshal(block)}/>",
        error_message=last_error.message,
    )


async def parse_blocks_parallel(
    root_block: Block, all_block: Dict[str, Block]
) -> BlockParseResult:
    #  按深度遍历的方式进行并行遍历
    tasks = []
    results = []
    if root_block.children:
        for children in root_block.children:
            children_block = all_block[children]
            tasks.append(parse_blocks_parallel(children_block, all_block))
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)

    parse_context = ParseContext(all_blocks=all_block, children_results=results)
    return await parse_block_with_fallback(root_block, parse_context)
