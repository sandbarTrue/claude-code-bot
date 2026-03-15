"""
飞书画板解析器 - 改进版本
将飞书画板内容转换为 Mermaid 图表
"""

import json
from collections import defaultdict
from typing import Any, Dict, List, Optional, Set

from lark_oapi.api.board.v1 import WhiteboardNode
from lark_oapi.api.docx.v1 import Block

from app.biz.lark_doc_parsers.core.annotations import BlockType
from app.biz.lark_doc_parsers.models.lark_doc_enums import BlockTypeEnum
from app.biz.lark_doc_parsers.models.parse_models import BlockParseResult, ParseContext
from app.client.lark_http_api import fetch_lark_whiteboard_nodes
from app.utils.logger import get_logger

logger = get_logger(__name__)


class WhiteboardDataExtractor:
    """从画板节点数据中提取有用信息的工具类"""

    @staticmethod
    def extract_text_from_text_data(text_data: Any) -> str:
        """从文本数据对象中提取文本内容"""
        if not text_data:
            return ""

        # 处理不同类型的文本数据结构
        if hasattr(text_data, "text"):
            return str(text_data.text)
        elif isinstance(text_data, dict):
            if "text" in text_data:
                return str(text_data["text"])
            elif "data" in text_data and isinstance(text_data["data"], list):
                # 处理 captions.data 结构
                texts = []
                for item in text_data["data"]:
                    if isinstance(item, dict) and "text" in item:
                        texts.append(str(item["text"]))
                return "".join(texts)
        elif hasattr(text_data, "data") and hasattr(text_data.data, "__iter__"):
            # 处理 SDK 对象结构
            texts = []
            for item in text_data.data:
                if hasattr(item, "text") and item.text:
                    texts.append(str(item.text))
            return "".join(texts)

        return ""

    @staticmethod
    def extract_shape_type(node_data: dict) -> str:
        """提取形状类型"""
        if "composite_shape" in node_data and node_data["composite_shape"]:
            if isinstance(node_data["composite_shape"], dict):
                return node_data["composite_shape"].get("type", "round_rect")
            elif hasattr(node_data["composite_shape"], "type"):
                return str(node_data["composite_shape"].type)
        return "round_rect"


class WhiteboardNodeProcessor:
    """处理画板节点数据，生成 Mermaid 图表"""

    def __init__(self, nodes_data: List[WhiteboardNode]):
        self.nodes_data = nodes_data
        self.node_map = {node.id: node for node in nodes_data}
        self.extractor = WhiteboardDataExtractor()

    def get_flowchart_nodes(self) -> List[WhiteboardNode]:
        """获取流程图节点（非连接线）"""
        flowchart_nodes = []
        for node_data in self.nodes_data:
            if node_data.type != "connector":
                flowchart_nodes.append(node_data)
        return flowchart_nodes

    def generate_mermaid_flowchart(self) -> str:
        """生成 Mermaid 流程图"""
        flowchart_nodes = self.get_flowchart_nodes()
        if not flowchart_nodes:
            return ""

        lines = ["```mermaid", "graph TD"]

        # 为每个节点生成定义
        node_id_map = {}
        for i, node_data in enumerate(flowchart_nodes):
            node_id = f"N{i}"
            node_id_map[node_data.id] = node_id
            text = "node"
            if node_data.type == "text_shape" or node_data.type == "composite_shape":
                # 获取节点文本
                text = node_data.text.text
                if not text:
                    text = node_data.type or "node"

            # 清理文本
            text = text.replace('"', "'").replace("\n", " ").strip()

            # 根据类型选择节点样式
            node_type = node_data.type
            if node_type == "composite_shape":
                shape_type = node_data.composite_shape
                if shape_type == "diamond":
                    # 菱形 - 决策节点
                    lines.append(f"    {node_id}{{{text}}}")
                elif shape_type == "round_rect2":
                    # 全圆角矩形 - 结束节点
                    lines.append(f"    {node_id}([{text}])")
                else:
                    # 默认矩形
                    lines.append(f"    {node_id}[{text}]")
            else:
                # 其他类型使用默认矩形
                lines.append(f"    {node_id}[{text}]")

        connections = defaultdict(list)

        for node in [node for node in self.nodes_data if node.type == "connector"]:
            connections[node.connector.start_object.id].append(node)

        # 生成连接关系
        for start_id, connections_list in connections.items():
            if start_id in node_id_map:
                start_node_id = node_id_map[start_id]
                for connection in connections_list:
                    end_id = connection.connector.end_object.id
                    if end_id in node_id_map:
                        end_node_id = node_id_map[end_id]
                        label = connection.text
                        if label:
                            # 有标签的连接
                            lines.append(
                                f"    {start_node_id} -- {label} --> {end_node_id}"
                            )
                        else:
                            # 无标签的连接
                            lines.append(f"    {start_node_id} --> {end_node_id}")

        lines.append("```")
        return "\n".join(lines)

    def generate_simple_table(self) -> str:
        """生成简单的表格表示"""
        table_nodes = [node for node in self.nodes_data if node.type == "table"]
        if not table_nodes:
            return ""

        lines = []
        for table_node in table_nodes:
            table_info = table_node.table
            if table_info.title:
                lines.append(f"**{table_info['title']}**")

            # 简化的表格表示
            if table_info.cells:
                lines.append("| 单元格 | 内容 |")
                lines.append("|--------|------|")
                for i, cell in enumerate(table_info.cells):
                    if cell.text:
                        cell_text = cell.text.text
                    else:
                        cell_text = "merge"
                    lines.append(f"| 单元格{i+1} | {cell_text or ' '} |")

        return "\n".join(lines) if lines else ""

    def generate_markdown(self) -> str:
        """生成完整的 Markdown 内容"""
        flowchart = self.generate_mermaid_flowchart()
        table_content = self.generate_simple_table()

        parts = []
        if flowchart:
            parts.append(flowchart)
        if table_content:
            parts.append("### 表格\n" + table_content)

        if not parts:
            return "*画板内容为空或无法解析*"

        return "\n\n".join(parts)


@BlockType(block_type=BlockTypeEnum.WHITEBOARD.id, description="画板解析器")
async def whiteboard_parse(
    block: Block, parse_context: ParseContext
) -> BlockParseResult:
    """
    解析飞书画板块，将其转换为 Mermaid 图表

    Args:
        block: 画板块对象，包含 board.token 用于获取画板数据
        parse_context: 解析上下文，包含所有块和子块解析结果

    Returns:
        BlockParseResult: 解析结果，包含 Mermaid 图表的 Markdown 字符串
    """
    try:
        # 获取 board 数据
        board_data = block.board
        board_token = board_data.token
        if not board_token:
            return BlockParseResult(
                block_id=block.block_id,
                success=False,
                markdown_str="*画板令牌缺失*",
                error_message="画板块缺少 board.token 属性",
            )

        logger.info(f"开始解析画板，token: {board_token}")

        # 2. 获取画板节点数据
        try:
            nodes = fetch_lark_whiteboard_nodes(board_token)
            if not nodes:
                return BlockParseResult(
                    block_id=block.block_id,
                    success=False,
                    markdown_str="*画板内容为空*",
                    error_message="无法获取画板节点数据",
                )
        except Exception as e:
            logger.error(f"获取画板节点失败: {e}", exc_info=True)
            return BlockParseResult(
                block_id=block.block_id,
                success=False,
                markdown_str="*画板数据获取失败*",
                error_message=f"获取画板节点失败: {str(e)}",
            )

        logger.info(f"成功获取画板节点，共 {len(nodes)} 个节点")

        # 3. 处理节点数据并生成 Mermaid 图表
        processor = WhiteboardNodeProcessor(nodes)
        markdown_content = processor.generate_markdown()

        return BlockParseResult(
            block_id=block.block_id,
            success=True,
            markdown_str=markdown_content,
            error_message="",
        )

    except Exception as e:
        logger.error(f"解析画板失败: {e}", exc_info=True)
        return BlockParseResult(
            block_id=block.block_id,
            success=False,
            markdown_str="*画板解析失败*",
            error_message=f"解析画板时发生错误: {str(e)}",
        )
