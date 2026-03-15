"""
飞书文档图片块解析器
支持图片块解析
"""

from typing import Dict, List

from lark_oapi.api.docx.v1 import Block

from app.biz.lark_doc_parsers.core.annotations import BlockType
from app.biz.lark_doc_parsers.models.lark_doc_enums import BlockTypeEnum
from app.biz.lark_doc_parsers.models.parse_models import BlockParseResult, ParseContext


@BlockType(block_type=BlockTypeEnum.IMAGE.id, description="图片")
async def parse_image(block: Block, parse_context: ParseContext) -> BlockParseResult:
    """
    解析图片块

    Args:
        block: 图片块对象
        parse_context: 解析上下文，包含所有块和子块解析结果

    Returns:
        BlockParseResult: 解析结果
    """
    try:
        # 获取图片信息
        if not hasattr(block, "image") or block.image is None:
            return BlockParseResult(
                block_id=block.block_id,
                success=False,
                markdown_str="",
                error_message="图片块缺少image属性",
            )

        # 获取图片token（用于构建图片URL）
        image_token = ""
        if hasattr(block.image, "token") and block.image.token:
            image_token = block.image.token
        else:
            return BlockParseResult(
                block_id=block.block_id,
                success=False,
                markdown_str="",
                error_message="图片块缺少token属性",
            )

        # 获取图片尺寸信息（可选）
        width = None
        height = None
        if hasattr(block.image, "width") and block.image.width:
            width = block.image.width
        if hasattr(block.image, "height") and block.image.height:
            height = block.image.height

        # 获取对齐方式（可选）
        align = None
        if hasattr(block.image, "align") and block.image.align:
            align_map = {1: "left", 2: "center", 3: "right"}
            align = align_map.get(block.image.align)

        # 构建图片URL
        # 注意：这里需要根据实际的飞书图片URL格式来构建
        # 通常格式为：https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/all/{token}/
        image_url = f"https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/all/{image_token}/"

        # 构建Markdown图片格式
        alt_text = "image"  # 默认替代文本

        # 如果提供了尺寸信息，可以构建带尺寸的图片标签
        if width and height:
            if align:
                # 使用HTML格式来支持对齐
                markdown_str = f'<img src="{image_url}" alt="{alt_text}" width="{width}" height="{height}" style="display: block; margin: auto;" />'
                if align != "center":
                    markdown_str = f'<img src="{image_url}" alt="{alt_text}" width="{width}" height="{height}" style="float: {align};" />'
            else:
                # 使用标准Markdown格式
                markdown_str = f"![{alt_text}]({image_url})"
        else:
            # 标准Markdown格式
            markdown_str = f"![{alt_text}]({image_url})"

        # 添加子块内容（虽然图片通常没有子块，但为了完整性考虑）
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
            error_message=f"解析图片失败: {str(e)}",
        )
