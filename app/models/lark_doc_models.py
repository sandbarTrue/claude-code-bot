"""
文档链接处理模块的数据模型定义
"""

from enum import Enum


class DocumentType(str, Enum):
    """文档类型枚举"""

    WIKI = "wiki"
    DOCX = "docx"
    SHEET = "sheet"  # 未来扩展
    BITABLE = "bitable"  # 未来扩展


def parse_doc_type(doc_type_str: str) -> DocumentType:
    return DocumentType(doc_type_str)
