"""Deprecated: system-side Feishu doc parsing.

This project previously auto-fetched and parsed Feishu doc/wiki URLs on the server side.
That behavior has been removed. Any Feishu document fetching/reading should now be
handled by the agent layer (e.g., via MCP tools) when explicitly requested.

This module is retained temporarily to avoid breaking imports in downstream forks,
but the public APIs now raise to prevent accidental reintroduction of implicit fetches.
"""

from __future__ import annotations

from typing import Optional


async def parse_lark_doc_by_token(doc_type: str, doc_token: str) -> Optional[str]:
    raise RuntimeError(
        "System-side Feishu doc parsing has been removed; use agent-side tooling instead."
    )


def parse_lark_doc_by_url(lark_url: str) -> Optional[str]:
    raise RuntimeError(
        "System-side Feishu doc parsing has been removed; use agent-side tooling instead."
    )
