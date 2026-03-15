"""
飞书文档列表块解析器
支持无序列表和有序列表解析
"""

from typing import Dict, List

from lark_oapi.api.docx.v1 import Block

from app.biz.lark_doc_parsers.core.annotations import BlockType
from app.biz.lark_doc_parsers.models.lark_doc_enums import BlockTypeEnum
from app.biz.lark_doc_parsers.models.parse_models import BlockParseResult, ParseContext
from app.biz.lark_doc_parsers.parsers.common_element_parse import parse_text_element


async def parse_list_elements(elements: List) -> str:
    """
    解析列表元素内容

    Args:
        elements: 文本元素列表

    Returns:
        解析后的文本字符串
    """
    content = ""
    for element in elements:
        content += await parse_text_element(element)
    return content


@BlockType(block_type=BlockTypeEnum.UNORDERED_LIST.id, description="无序列表")
async def parse_unordered_list(
    block: Block, parse_context: ParseContext
) -> BlockParseResult:
    """
    解析无序列表块

    Args:
        block: 无序列表块对象
        parse_context: 解析上下文，包含所有块和子块解析结果

    Returns:
        BlockParseResult: 解析结果
    """
    try:
        # 获取列表内容
        if not hasattr(block, "bullet") or block.bullet is None:
            return BlockParseResult(
                block_id=block.block_id,
                success=False,
                markdown_str="",
                error_message="无序列表块缺少bullet属性",
            )

        # 解析列表项内容
        list_content = ""
        if hasattr(block.bullet, "elements") and block.bullet.elements:
            list_content = await parse_list_elements(block.bullet.elements)

        # 构建Markdown无序列表
        markdown_str = f"- {list_content}"

        # 添加子块内容（通常是嵌套列表）
        if parse_context.children_results:
            for child_result in parse_context.children_results:
                if child_result.success:
                    # 为子块内容添加缩进
                    child_lines = child_result.markdown_str.split("\n")
                    indented_child = "\n".join(f"  {line}" for line in child_lines)
                    markdown_str += f"\n{indented_child}"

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
            error_message=f"解析无序列表失败: {str(e)}",
        )


@BlockType(block_type=BlockTypeEnum.ORDERED_LIST.id, description="有序列表")
async def parse_ordered_list(
    block: Block, parse_context: ParseContext
) -> BlockParseResult:
    """
    解析有序列表块

    Args:
        block: 有序列表块对象
        parse_context: 解析上下文，包含所有块和子块解析结果

    Returns:
        BlockParseResult: 解析结果
    """
    try:
        # 获取列表内容
        if not hasattr(block, "ordered") or block.ordered is None:
            return BlockParseResult(
                block_id=block.block_id,
                success=False,
                markdown_str="",
                error_message="有序列表块缺少ordered属性",
            )

        # 解析列表项内容
        list_content = ""
        if hasattr(block.ordered, "elements") and block.ordered.elements:
            list_content = await parse_list_elements(block.ordered.elements)

        # 获取列表编号
        list_number = "1."
        if hasattr(block.ordered, "style") and block.ordered.style:
            if hasattr(block.ordered.style, "sequence"):
                # 如果指定了起始编号，使用它
                if (
                    block.ordered.style.sequence
                    and block.ordered.style.sequence != "auto"
                ):
                    try:
                        list_number = f"{int(block.ordered.style.sequence)}."
                    except:
                        list_number = "1."

        # 构建Markdown有序列表
        markdown_str = f"{list_number} {list_content}"

        # 添加子块内容（通常是嵌套列表）
        if parse_context.children_results:
            for child_result in parse_context.children_results:
                if child_result.success:
                    # 为子块内容添加缩进
                    child_lines = child_result.markdown_str.split("\n")
                    indented_child = "\n".join(f"  {line}" for line in child_lines)
                    markdown_str += f"\n{indented_child}"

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
            error_message=f"解析有序列表失败: {str(e)}",
        )
