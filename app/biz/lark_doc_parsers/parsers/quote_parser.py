"""
飞书文档引用块解析器
支持引用块解析
"""

from typing import Dict, List

from lark_oapi.api.docx.v1 import Block

from app.biz.lark_doc_parsers.core.annotations import BlockType
from app.biz.lark_doc_parsers.models.lark_doc_enums import BlockTypeEnum
from app.biz.lark_doc_parsers.models.parse_models import BlockParseResult, ParseContext
from app.biz.lark_doc_parsers.parsers.common_element_parse import parse_text_element


@BlockType(block_type=BlockTypeEnum.QUOTE.id, description="引用块")
async def parse_quote(block: Block, parse_context: ParseContext) -> BlockParseResult:
    """
    解析引用块

    Args:
        block: 引用块对象
        parse_context: 解析上下文，包含所有块和子块解析结果

    Returns:
        BlockParseResult: 解析结果
    """
    try:
        # 获取引用内容
        if not hasattr(block, "quote") or block.quote is None:
            return BlockParseResult(
                block_id=block.block_id,
                success=False,
                markdown_str="",
                error_message="引用块缺少quote属性",
            )

        # 解析引用内容
        quote_content = ""
        if hasattr(block.quote, "elements") and block.quote.elements:
            for element in block.quote.elements:
                quote_content += await parse_text_element(element)

        # 构建Markdown引用格式
        # 每行前添加 > 符号
        quote_lines = quote_content.split("\n")
        quoted_lines = [f"> {line}" for line in quote_lines if line.strip()]
        markdown_str = "\n".join(quoted_lines)

        # 添加子块内容（通常是嵌套的引用或其他块）
        if parse_context.children_results:
            for child_result in parse_context.children_results:
                if child_result.success:
                    # 为子块内容添加引用符号
                    child_lines = child_result.markdown_str.split("\n")
                    quoted_child_lines = [
                        f"> {line}" for line in child_lines if line.strip()
                    ]
                    quoted_child = "\n".join(quoted_child_lines)
                    markdown_str += f"\n{quoted_child}"

        return BlockParseResult(
            block_id=block.block_id,
            success=True,
            markdown_str=markdown_str,
            error_message="",
        )

    except Exception as e:
        return BlockParseResult(
            block_id=block.block_id,
            success=False,
            markdown_str="",
            error_message=f"解析引用块失败: {str(e)}",
        )
