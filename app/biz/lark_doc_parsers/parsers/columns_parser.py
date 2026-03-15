"""
分栏布局块类型解析器
支持 COLUMNS (24) 和 COLUMN (25) 块类型的解析
"""

import asyncio
from typing import List, Optional

from lark_oapi.api.docx.v1 import Block

from app.biz.lark_doc_parsers.core.annotations import BlockType
from app.biz.lark_doc_parsers.models.lark_doc_enums import BlockTypeEnum
from app.biz.lark_doc_parsers.models.parse_models import BlockParseResult, ParseContext
from app.utils.logger import get_logger

logger = get_logger(__name__)


@BlockType(block_type=BlockTypeEnum.COLUMNS.id, description="分栏布局块", priority=10)
async def parse_columns(block: Block, parse_context: ParseContext) -> BlockParseResult:
    """ """
    try:
        # 获取子列块的内容
        column_contents = [
            result.markdown_str for result in parse_context.children_results
        ]

        # 如果没有子内容，返回空结果
        if not column_contents:
            return BlockParseResult(
                block_id=block.block_id, success=True, markdown_str="", error_message=""
            )

        # 生成HTML表格模拟分栏布局
        markdown_lines = []

        # 方案一：HTML表格模拟（推荐）
        markdown_lines.append("<table>")
        markdown_lines.append("<tr>")
        for i, content in enumerate(column_contents):
            if content.strip():
                markdown_lines.append(f"<td>")
                markdown_lines.append(content)
                markdown_lines.append("</td>")

        markdown_lines.append("</tr>")
        markdown_lines.append("</table>")

        columns_markdown = "\n".join(markdown_lines) + "\n"

        return BlockParseResult(
            block_id=block.block_id,
            success=True,
            markdown_str=columns_markdown,
            error_message="",
        )

    except Exception as e:
        logger.error(f"解析分栏布局块失败: {str(e)}", exc_info=True)
        return BlockParseResult(
            block_id=block.block_id,
            success=False,
            markdown_str="",
            error_message=f"解析分栏布局块失败: {str(e)}",
        )


@BlockType(block_type=BlockTypeEnum.COLUMN.id, description="分栏列块", priority=10)
async def parse_column(block: Block, parse_context: ParseContext) -> BlockParseResult:
    """
    解析分栏列块

    数据结构：
    block.column = {
        "style": {
            "width_ratio": 50,  # 宽度比例（自定义布局时）
            "column_index": 0   # 列索引
        },
        "children": ["text_block_id", "image_block_id"]  # 列内内容块ID列表
    }
    """
    try:
        return BlockParseResult(
            block_id=block.block_id,
            success=True,
            markdown_str="\n".join(
                [child.markdown_str for child in parse_context.children_results]
            ),
            error_message="",
        )
    except Exception as e:
        logger.error(f"解析分栏列块失败: {str(e)}", exc_info=True)
        return BlockParseResult(
            block_id=block.block_id,
            success=False,
            markdown_str="",
            error_message=f"解析分栏列块失败: {str(e)}",
        )
