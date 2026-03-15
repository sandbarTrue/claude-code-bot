"""
飞书文档代码块解析器
支持代码块解析，包括语言高亮和格式化
"""

from typing import Dict, List

from lark_oapi.api.docx.v1 import Block

from app.biz.lark_doc_parsers.core.annotations import BlockType
from app.biz.lark_doc_parsers.models.lark_doc_enums import BlockTypeEnum, Language
from app.biz.lark_doc_parsers.models.parse_models import BlockParseResult, ParseContext
from app.biz.lark_doc_parsers.parsers.common_element_parse import (
    parse_comment_text,
    parse_text_element,
)


def get_language_name(language_id: int) -> str:
    """
    根据语言ID获取语言名称

    Args:
        language_id: 语言ID

    Returns:
        语言名称
    """
    try:
        language_enum = (
            Language.from_id(language_id) if hasattr(Language, "from_id") else None
        )
        if language_enum:
            return language_enum.description.lower()
    except:
        pass

    # 手动映射常见的语言ID
    language_map = {
        1: "plaintext",
        2: "abap",
        8: "csharp",
        9: "cpp",
        10: "c",
        12: "css",
        13: "coffeescript",
        15: "dart",
        22: "go",
        24: "html",
        26: "http",
        27: "haskell",
        28: "json",
        29: "java",
        30: "javascript",
        31: "julia",
        32: "kotlin",
        33: "latex",
        36: "matlab",
        39: "markdown",
        43: "php",
        44: "perl",
        49: "python",
        50: "r",
        52: "ruby",
        53: "rust",
        55: "sql",
        57: "scala",
        60: "shell",
        61: "swift",
        63: "typescript",
        66: "xml",
        67: "yaml",
    }

    return language_map.get(language_id, "plaintext")


@BlockType(block_type=BlockTypeEnum.CODE.id, description="代码块")
async def parse_code(block: Block, parse_context: ParseContext) -> BlockParseResult:
    """
    解析代码块

    Args:
        block: 代码块对象
        parse_context: 解析上下文，包含所有块和子块解析结果

    Returns:
        BlockParseResult: 解析结果
    """
    try:
        # 获取代码内容
        if block.code is None:
            return BlockParseResult(
                block_id=block.block_id,
                success=False,
                markdown_str="",
                error_message="代码块缺少code属性",
            )

        # 解析代码内容
        code_content = ""
        if block.code.elements:
            for element in block.code.elements:
                code_content += await parse_text_element(element)

        # 获取语言信息
        language = "plaintext"
        if block.code.style:
            language = get_language_name(block.code.style.language)

        # comment = ""
        # if block.comment_ids:
        #     for comment_id in block.comment_ids:
        #         comment += await parse_comment_text(comment_id, doc_token=)

        # 构建Markdown代码块
        markdown_str = f"```{language}\n{code_content}\n```"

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
            error_message=f"解析代码块失败: {str(e)}",
        )
