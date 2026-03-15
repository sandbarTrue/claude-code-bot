from collections import defaultdict
from typing import Dict, List, Tuple

from app.biz.lark_doc_parsers.models.parse_models import BlockParser


class BlockParserRegistry:
    def __init__(self) -> None:
        # block_type -> List[(priority, parser)]
        self._parsers: Dict[int, List[Tuple[int, BlockParser]]] = defaultdict(list)

    def register(self, block_type: int, priority: int, parser: BlockParser) -> None:
        # 校验 priority 不重复
        for p, _ in self._parsers[block_type]:
            if p == priority:
                raise ValueError(
                    f"Duplicate priority={priority} " f"for block_type={block_type}"
                )

        # 注册
        self._parsers[block_type].append((priority, parser))

        # 保持按 priority 降序
        self._parsers[block_type].sort(key=lambda x: x[0], reverse=True)

    def get_chain(self, block_type: int) -> List[BlockParser]:

        if block_type not in self._parsers:
            return []

        return [parser for _, parser in self._parsers[block_type]]


block_parser_registry = BlockParserRegistry()
