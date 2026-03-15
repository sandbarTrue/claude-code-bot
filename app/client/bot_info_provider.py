from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Optional

from app.client.lark_http_api import fetch_bot_info
from app.models.lark_models import BotInfo


@dataclass
class _CacheEntry:
    value: Optional[BotInfo]
    expires_at: float


class BotInfoProvider:
    """Async bot info provider with in-process TTL cache.

    - TTL default: 2 hours
    - Single-flight: concurrent misses share one in-flight refresh
    """

    def __init__(self, ttl_seconds: int = 2 * 60 * 60):
        self._ttl_seconds = ttl_seconds
        self._lock = asyncio.Lock()
        self._cache: Optional[_CacheEntry] = None

    async def get_bot_info(self) -> Optional[BotInfo]:
        now = time.time()
        cached = self._cache
        if cached and cached.expires_at > now:
            return cached.value

        async with self._lock:
            # double-check after acquiring lock
            now = time.time()
            cached = self._cache
            if cached and cached.expires_at > now:
                return cached.value

            bot_info = await fetch_bot_info()
            self._cache = _CacheEntry(value=bot_info, expires_at=now + self._ttl_seconds)
            return bot_info


bot_info_provider = BotInfoProvider()
