"""
表格块类型解析器单元测试
"""

import pytest

pytest.skip(
    "Feishu doc parsing is deprecated; parser tests are not maintained",
    allow_module_level=True,
)

import asyncio
from unittest.mock import MagicMock, Mock

import pytest

from app.biz.lark_doc_parsers.models.block_models import DocumentBlock
from app.biz.lark_doc_parsers.models.parse_models import ParseContext
from app.biz.lark_doc_parsers.parsers.table_parser import parse_table, parse_table_cell


class TestTableParser:
    """测试表格解析器"""

    @pytest.fixture
    def mock_parse_context(self):
        """创建模拟的解析上下文"""
        context = Mock(spec=ParseContext)
        context.all_blocks = {}
        context.children_results = []
        return context

    def create_mock_text_element(self, content):
        """创建模拟的文本元素"""
        element = Mock()
        element.type = "text"
        element.text = content
        return element

    def create_mock_block_with_table(self, cells_data):
        """创建包含表格数据的模拟块"""
        block = Mock(spec=DocumentBlock)
        block.block_id = "test_table_block"

        # 创建表格数据
        table_data = Mock()
        table_data.cells = []

        for cell_data in cells_data:
            cell = Mock()
            cell.block_id = cell_data.get("block_id", "cell_1")

            # 创建文本数据
            if "text" in cell_data:
                text_data = Mock()
                text_data.elements = []
                for text_content in cell_data["text"]:
                    text_data.elements.append(
                        self.create_mock_text_element(text_content)
                    )
                cell.text = text_data
            else:
                cell.text = None

            # 创建样式数据
            style_data = Mock()
            style_data.row_index = cell_data.get("row_index", 0)
            style_data.column_index = cell_data.get("column_index", 0)
            style_data.row_span = cell_data.get("row_span", 1)
            style_data.column_span = cell_data.get("column_span", 1)
            cell.style = style_data

            table_data.cells.append(cell)

        block.table = table_data
        return block

    @pytest.mark.asyncio
    async def test_parse_simple_table(self, mock_parse_context):
        """测试解析简单表格"""
        # 创建2x2表格数据
        cells_data = [
            {
                "block_id": "cell_1",
                "text": ["单元格1"],
                "row_index": 0,
                "column_index": 0,
            },
            {
                "block_id": "cell_2",
                "text": ["单元格2"],
                "row_index": 0,
                "column_index": 1,
            },
            {
                "block_id": "cell_3",
                "text": ["单元格3"],
                "row_index": 1,
                "column_index": 0,
            },
            {
                "block_id": "cell_4",
                "text": ["单元格4"],
                "row_index": 1,
                "column_index": 1,
            },
        ]

        block = self.create_mock_block_with_table(cells_data)

        # 模拟parse_text_element函数
        async def mock_parse_text_element(element):
            return element.text

        # 使用monkeypatch替换实际的parse_text_element
        import app.biz.lark_doc_parsers.parsers.table_parser as table_module

        table_module.parse_text_element = mock_parse_text_element

        result = await parse_table(block, mock_parse_context)

        assert result.success is True
        assert "| 单元格1 | 单元格2 |" in result.markdown_str
        assert "| 单元格3 | 单元格4 |" in result.markdown_str
        assert "|---|---|" in result.markdown_str  # 分隔线

    @pytest.mark.asyncio
    async def test_parse_empty_table(self, mock_parse_context):
        """测试解析空表格"""
        block = Mock(spec=DocumentBlock)
        block.block_id = "empty_table"

        table_data = Mock()
        table_data.cells = []
        block.table = table_data

        result = await parse_table(block, mock_parse_context)

        assert result.success is True
        assert result.markdown_str == ""

    @pytest.mark.asyncio
    async def test_parse_table_without_table_attribute(self, mock_parse_context):
        """测试解析没有table属性的块"""
        block = Mock(spec=DocumentBlock)
        block.block_id = "no_table_block"
        # 不设置table属性

        result = await parse_table(block, mock_parse_context)

        assert result.success is False
        assert "表格块缺少table属性" in result.error_message

    @pytest.mark.asyncio
    async def test_parse_table_cell(self, mock_parse_context):
        """测试解析表格单元格"""
        block = Mock(spec=DocumentBlock)
        block.block_id = "test_cell"

        # 创建单元格数据
        cell_data = Mock()

        # 创建文本数据
        text_data = Mock()
        text_data.elements = []
        text_data.elements.append(self.create_mock_text_element("单元格内容"))
        cell_data.text = text_data

        block.table_cell = cell_data

        # 模拟parse_text_element函数
        async def mock_parse_text_element(element):
            return element.text

        import app.biz.lark_doc_parsers.parsers.table_parser as table_module

        table_module.parse_text_element = mock_parse_text_element

        result = await parse_table_cell(block, mock_parse_context)

        assert result.success is True
        assert result.markdown_str == "单元格内容"

    @pytest.mark.asyncio
    async def test_parse_table_cell_with_children(self, mock_parse_context):
        """测试解析包含子块的表格单元格"""
        block = Mock(spec=DocumentBlock)
        block.block_id = "test_cell_with_children"

        # 创建单元格数据
        cell_data = Mock()
        cell_data.text = None  # 没有直接文本
        block.table_cell = cell_data

        # 模拟子块解析结果
        mock_child_result = Mock()
        mock_child_result.success = True
        mock_child_result.markdown_str = "子块内容"
        mock_parse_context.children_results = [mock_child_result]

        result = await parse_table_cell(block, mock_parse_context)

        assert result.success is True
        assert "子块内容" in result.markdown_str

    @pytest.mark.asyncio
    async def test_parse_table_cell_without_attribute(self, mock_parse_context):
        """测试解析没有table_cell属性的块"""
        block = Mock(spec=DocumentBlock)
        block.block_id = "no_cell_block"
        # 不设置table_cell属性

        result = await parse_table_cell(block, mock_parse_context)

        assert result.success is False
        assert "表格单元格块缺少table_cell属性" in result.error_message

    @pytest.mark.asyncio
    async def test_parse_table_with_merged_cells(self, mock_parse_context):
        """测试解析包含合并单元格的表格"""
        # 创建包含合并单元格的表格数据
        cells_data = [
            {
                "block_id": "cell_1",
                "text": ["标题1"],
                "row_index": 0,
                "column_index": 0,
                "column_span": 2,
            },
            {
                "block_id": "cell_2",
                "text": ["标题2"],
                "row_index": 0,
                "column_index": 2,
            },
            {
                "block_id": "cell_3",
                "text": ["内容1"],
                "row_index": 1,
                "column_index": 0,
            },
            {
                "block_id": "cell_4",
                "text": ["内容2"],
                "row_index": 1,
                "column_index": 1,
            },
            {
                "block_id": "cell_5",
                "text": ["内容3"],
                "row_index": 1,
                "column_index": 2,
            },
        ]

        block = self.create_mock_block_with_table(cells_data)

        # 模拟parse_text_element函数
        async def mock_parse_text_element(element):
            return element.text

        import app.biz.lark_doc_parsers.parsers.table_parser as table_module

        table_module.parse_text_element = mock_parse_text_element

        result = await parse_table(block, mock_parse_context)

        assert result.success is True
        # 验证表格内容被正确解析
        assert "标题1" in result.markdown_str
        assert "内容1" in result.markdown_str
