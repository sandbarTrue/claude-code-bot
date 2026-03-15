"""
飞书文档分割线块解析器
支持分割线块解析
"""

from typing import Dict, List

from lark_oapi.api.docx.v1 import Block

from app.biz.lark_doc_parsers.core.annotations import BlockType
from app.biz.lark_doc_parsers.models.lark_doc_enums import BlockTypeEnum
from app.biz.lark_doc_parsers.models.parse_models import BlockParseResult, ParseContext


@BlockType(block_type=BlockTypeEnum.DIVIDER.id, description="分割线")
async def parse_divider(block: Block, parse_context: ParseContext) -> BlockParseResult:
    """
    解析分割线块

    Args:
        block: 分割线块对象
        parse_context: 解析上下文，包含所有块和子块解析结果

    Returns:
        BlockParseResult: 解析结果
    """
    try:
        # 分割线在Markdown中通常用三个或更多的连字符、星号或下划线表示
        # 这里我们使用三个连字符，这是最常用的格式
        markdown_str = "---"

        # 添加子块内容（虽然分割线通常没有子块，但为了完整性考虑）
        if parse_context.children_results:
            children_content = []
            for child_result in parse_context.children_results:
                if child_result.success:
                    children_content.append(child_result.markdown_str)

            if children_content:
                markdown_str += "\n" + "\n".join(children_content)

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
            error_message=f"解析分割线失败: {str(e)}",
        )
