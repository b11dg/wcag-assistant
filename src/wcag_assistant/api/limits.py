"""In-memory per-key rate limiting.

A single-process sliding window is enough for v1; a shared store (Redis) can
replace this class when the API runs with multiple workers.
"""

from __future__ import annotations

import asyncio
import math
import time
from collections import deque
from collections.abc import Callable


class InMemoryRateLimiter:
    def __init__(
        self,
        limit_per_minute: int,
        *,
        window_seconds: float = 60.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if limit_per_minute <= 0:
            raise ValueError("limit_per_minute must be positive")
        if window_seconds <= 0:
            raise ValueError("window_seconds must be positive")
        self.limit = limit_per_minute
        self.window_seconds = window_seconds
        self._clock = clock
        self._events: dict[str, deque[float]] = {}
        self._lock = asyncio.Lock()

    async def allow(self, key: str) -> bool:
        """Record one request for ``key`` and return whether it is allowed."""
        now = self._clock()
        cutoff = now - self.window_seconds
        async with self._lock:
            events = self._events.setdefault(key, deque())
            while events and events[0] <= cutoff:
                events.popleft()
            if len(events) >= self.limit:
                return False
            events.append(now)
            return True

    async def retry_after(self, key: str) -> int:
        """Seconds until the oldest request leaves the window."""
        now = self._clock()
        async with self._lock:
            events = self._events.get(key)
            if not events:
                return 0
            return max(1, math.ceil(events[0] + self.window_seconds - now))
