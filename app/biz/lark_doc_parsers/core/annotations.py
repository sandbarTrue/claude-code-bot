from typing import Any, Awaitable, Callable, Dict, TypeVar

from app.biz.lark_doc_parsers.core.parser_registry import block_parser_registry
from app.biz.lark_doc_parsers.models.parse_models import BlockParser, BlockParseResult

F = TypeVar("F", bound=BlockParser)


def BlockType(
    *,
    block_type: int,
    description: str,
    priority: int = 10,
):
    """
    priority: 数值越大，优先级越高
    """

    def decorator(func: F) -> F:
        # 元信息
        func.block_type = block_type
        func.description = description
        func.priority = priority

        # 注册（import 阶段即校验）
        block_parser_registry.register(
            block_type=block_type,
            priority=priority,
            parser=func,
        )

        return func

    return decorator
