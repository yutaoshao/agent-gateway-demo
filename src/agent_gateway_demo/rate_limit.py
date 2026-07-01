"""Sliding-window rate limiting."""

from __future__ import annotations

import time
from collections import defaultdict, deque


class SlidingWindowRateLimiter:
    """Per-provider request limiter using monotonic timestamps."""

    def __init__(self, *, window_seconds: float = 60.0) -> None:
        self._window_seconds = window_seconds
        self._events: dict[str, deque[float]] = defaultdict(deque)

    def allow(
        self,
        provider_name: str,
        *,
        limit: int,
        now: float | None = None,
    ) -> bool:
        timestamp = time.monotonic() if now is None else now
        provider_events = self._events[provider_name]
        cutoff = timestamp - self._window_seconds
        while provider_events and provider_events[0] <= cutoff:
            provider_events.popleft()
        if len(provider_events) >= limit:
            return False
        provider_events.append(timestamp)
        return True

    def snapshot(self) -> dict[str, int]:
        return {
            provider_name: len(events) for provider_name, events in self._events.items()
        }
