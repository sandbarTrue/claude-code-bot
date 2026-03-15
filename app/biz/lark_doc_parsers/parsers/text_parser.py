"""
飞书文档文本块解析器
支持基础文本块解析，包括样式处理
"""

from typing import Dict, List

from lark_oapi.api.docx.v1 import Block

from app.biz.lark_doc_parsers.core.annotations import BlockType
from app.biz.lark_doc_parsers.models.lark_doc_enums import BlockTypeEnum
from app.biz.lark_doc_parsers.models.parse_models import BlockParseResult, ParseContext
from app.biz.lark_doc_parsers.parsers.common_element_parse import parse_text_element


@BlockType(block_type=BlockTypeEnum.TEXT.id, description="文本块")
async def parse_text(block: Block, parse_context: ParseContext) -> BlockParseResult:
    """
    解析文本块

    Args:
        block: 文本块对象
        parse_context: 解析上下文，包含所有块和子块解析结果

    Returns:
        BlockParseResult: 解析结果
    """
    try:
        # 获取文本内容
        if not hasattr(block, "text") or block.text is None:
            return BlockParseResult(
                block_id=block.block_id,
                success=False,
                markdown_str="",
                error_message="文本块缺少text属性",
            )

        # 解析文本元素
        text_content = ""
        if hasattr(block.text, "elements") and block.text.elements:
            for element in block.text.elements:
                text_content += await parse_text_element(element)

        # 处理样式信息
        style_info = ""
        if hasattr(block.text, "style") and block.text.style:
            # 处理对齐方式
            if hasattr(block.text.style, "align") and block.text.style.align:
                align_map = {1: "left", 2: "center", 3: "right"}
                align = align_map.get(block.text.style.align, "left")
                if align != "left":  # 只有非左对齐才需要处理
                    style_info = f'<div style="text-align: {align}">'
                    text_content = style_info + text_content + "</div>"

        # 添加子块内容
        if parse_context.children_results:
            for child_result in parse_context.children_results:
                if child_result.success:
                    text_content += "\n" + child_result.markdown_str

        return BlockParseResult(
            block_id=block.block_id,
            success=True,
            markdown_str=text_content,
            error_message="",
        )

    except Exception as e:
        return BlockParseResult(
            block_id=block.block_id,
            success=False,
            markdown_str="",
            error_message=f"解析文本块失败: {str(e)}",
        )
