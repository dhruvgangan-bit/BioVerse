from __future__ import annotations

import asyncio
import math
import time
from collections import deque

from fastapi import HTTPException, Request


class SlidingWindowRateLimiter:
    """Small, process-local rate limiter for expensive public endpoints."""

    def __init__(self, max_requests: int, window_seconds: float) -> None:
        if max_requests < 1 or window_seconds <= 0:
            raise ValueError("Rate-limit values must be positive")
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, deque[float]] = {}
        self._lock = asyncio.Lock()
        self._last_cleanup = 0.0

    async def allow(self, client_id: str) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - self.window_seconds

        async with self._lock:
            if now - self._last_cleanup >= self.window_seconds:
                expired_clients = [
                    key
                    for key, values in self._requests.items()
                    if not values or values[-1] <= cutoff
                ]
                for key in expired_clients:
                    del self._requests[key]
                self._last_cleanup = now

            timestamps = self._requests.setdefault(client_id, deque())
            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()

            if len(timestamps) >= self.max_requests:
                retry_after = max(1, math.ceil(self.window_seconds - (now - timestamps[0])))
                return False, retry_after

            timestamps.append(now)
            return True, 0


def client_identifier(request: Request) -> str:
    """Use the direct peer address; forwarded headers are not trusted by default."""
    return request.client.host if request.client else "unknown"


async def enforce_rate_limit(request: Request, limiter: SlidingWindowRateLimiter) -> None:
    allowed, retry_after = await limiter.allow(client_identifier(request))
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Please try again later.",
            headers={"Retry-After": str(retry_after)},
        )
