"""
表格块类型解析器
支持 TABLE (31) 和 TABLE_CELL (32) 块类型的解析
"""

import asyncio
import copy
from typing import Dict, List, Optional

from lark_oapi.api.docx.v1 import Block

from app.biz.lark_doc_parsers.core.annotations import BlockType
from app.biz.lark_doc_parsers.models.lark_doc_enums import BlockTypeEnum
from app.biz.lark_doc_parsers.models.parse_models import BlockParseResult, ParseContext
from app.biz.lark_doc_parsers.parsers.common_element_parse import parse_text_element
from app.utils.logger import get_logger

logger = get_logger(__name__)


@BlockType(block_type=BlockTypeEnum.TABLE.id, description="表格块", priority=10)
async def parse_table(block: Block, parse_context: ParseContext) -> BlockParseResult:
    """ """
    try:
        lines = []
        lines.append("| 单元格 | 内容 |")
        lines.append("|--------|------|")
        for i, cell in enumerate(parse_context.children_results):
            lines.append(f"| 单元格{i + 1} | {cell.markdown_str or ' '} |")
        return BlockParseResult(
            block_id=block.block_id,
            success=True,
            markdown_str="\n".join(lines),
            error_message="",
        )

    except Exception as e:
        logger.error(f"解析表格块失败: {str(e)}", exc_info=True)
        return BlockParseResult(
            block_id=block.block_id,
            success=False,
            markdown_str="",
            error_message=f"解析表格块失败: {str(e)}",
        )


@BlockType(
    block_type=BlockTypeEnum.TABLE_CELL.id, description="表格单元格块", priority=10
)
async def parse_table_cell(
    block: Block, parse_context: ParseContext
) -> BlockParseResult:
    """
    解析表格单元格块

    通常作为表格的子块处理，这里提供独立的解析支持
    """
    try:
        return BlockParseResult(
            block_id=block.block_id,
            success=True,
            markdown_str="".join(
                [result.markdown_str for result in parse_context.children_results]
            ),
            error_message="",
        )

    except Exception as e:
        logger.error(f"解析表格单元格块失败: {str(e)}", exc_info=True)
        return BlockParseResult(
            block_id=block.block_id,
            success=False,
            markdown_str="",
            error_message=f"解析表格单元格块失败: {str(e)}",
        )
