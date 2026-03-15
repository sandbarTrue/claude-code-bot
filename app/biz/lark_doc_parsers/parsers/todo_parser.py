"""
飞书文档待办事项块解析器
支持待办事项块解析，包括完成状态
"""

from typing import Dict, List

from lark_oapi.api.docx.v1 import Block

from app.biz.lark_doc_parsers.core.annotations import BlockType
from app.biz.lark_doc_parsers.models.lark_doc_enums import BlockTypeEnum
from app.biz.lark_doc_parsers.models.parse_models import BlockParseResult, ParseContext
from app.biz.lark_doc_parsers.parsers.common_element_parse import parse_text_element


@BlockType(block_type=BlockTypeEnum.TODO.id, description="待办事项")
async def parse_todo(block: Block, parse_context: ParseContext) -> BlockParseResult:
    """
    解析待办事项块

    Args:
        block: 待办事项块对象
        parse_context: 解析上下文，包含所有块和子块解析结果

    Returns:
        BlockParseResult: 解析结果
    """
    try:
        # 获取待办事项内容
        if not hasattr(block, "todo") or block.todo is None:
            return BlockParseResult(
                block_id=block.block_id,
                success=False,
                markdown_str="",
                error_message="待办事项块缺少todo属性",
            )

        # 解析待办事项文本内容
        todo_content = ""
        if hasattr(block.todo, "elements") and block.todo.elements:
            for element in block.todo.elements:
                todo_content += await parse_text_element(element)

        # 获取完成状态
        done = False
        if hasattr(block.todo, "style") and block.todo.style:
            if hasattr(block.todo.style, "done"):
                done = bool(block.todo.style.done)

        # 构建Markdown待办事项格式
        checkbox = "[x]" if done else "[ ]"
        markdown_str = f"- {checkbox} {todo_content}"

        # 添加子块内容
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
            error_message=f"解析待办事项失败: {str(e)}",
        )
