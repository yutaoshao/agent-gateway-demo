"""TTL response cache."""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CacheEntry:
    value: dict[str, Any]
    expires_at: float


class ResponseCache:
    """Small in-memory TTL cache for deterministic request payloads."""

    def __init__(self, *, ttl_seconds: int) -> None:
        self._ttl_seconds = ttl_seconds
        self._entries: dict[str, CacheEntry] = {}

    def get(self, key: str, *, now: float | None = None) -> dict[str, Any] | None:
        timestamp = time.monotonic() if now is None else now
        entry = self._entries.get(key)
        if entry is None:
            return None
        if entry.expires_at <= timestamp:
            self._entries.pop(key, None)
            return None
        return dict(entry.value)

    def set(self, key: str, value: dict[str, Any], *, now: float | None = None) -> None:
        if self._ttl_seconds <= 0:
            return
        timestamp = time.monotonic() if now is None else now
        self._entries[key] = CacheEntry(
            value=dict(value),
            expires_at=timestamp + self._ttl_seconds,
        )

    def snapshot(self) -> dict[str, int]:
        return {"entries": len(self._entries), "ttl_seconds": self._ttl_seconds}


def cache_key(payload: dict[str, Any]) -> str:
    """Create a stable hash key for a JSON-compatible payload."""
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()
