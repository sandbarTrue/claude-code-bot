import threading
from dataclasses import dataclass, field
from typing import Dict


@dataclass
class ChatOutputNotifier:
    """Track outbound message epochs per chat.

    Any bot outbound message to a chat should advance that chat's epoch.
    Consumers (e.g., tool execution card renderer) can detect that new bot
    content was sent and roll progress cards accordingly.

    Notes:
    - This is in-memory state; on process restart epochs reset.
    - Thread-safe for usage from multiple asyncio tasks.
    """

    _lock: threading.Lock = field(default_factory=threading.Lock)
    _epoch_by_chat_id: Dict[str, int] = field(default_factory=dict)

    def notify_output(self, *, chat_id: str, kind: str) -> int:
        """Increment epoch for a chat and return new value."""

        # kind is informational (for future debugging/metrics)
        _ = kind

        with self._lock:
            new_epoch = self._epoch_by_chat_id.get(chat_id, 0) + 1
            self._epoch_by_chat_id[chat_id] = new_epoch
            return new_epoch

    def get_epoch(self, *, chat_id: str) -> int:
        with self._lock:
            return self._epoch_by_chat_id.get(chat_id, 0)


chat_output_notifier = ChatOutputNotifier()
