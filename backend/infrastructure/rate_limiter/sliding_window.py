"""Sliding-window rate limiter implementation.

Single Responsibility: Only rate limiting logic.
Open/Closed: Extensible via subclassing for new eviction strategies.
Liskov Substitution: Drop-in replacement for any RateLimiterInterface.
"""
import asyncio
import time
from collections import defaultdict
from typing import Dict, List

from backend.infrastructure.rate_limiter.interfaces import RateLimiterInterface


class SlidingWindowRateLimiter(RateLimiterInterface):
    """
    Rate limiter using a sliding window algorithm.
    Limits the number of requests per second for each client_id (IP).
    """

    def __init__(self, max_requests: int = 10, window_seconds: float = 1.0) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._requests: Dict[str, List[float]] = defaultdict(list)
        self._locks: Dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        self._cleanup_lock = asyncio.Lock()
        self._last_cleanup = time.time()
        self._cleanup_interval = 60.0

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _cleanup_old_requests(self, client_id: str, current_time: float) -> None:
        cutoff = current_time - self._window_seconds
        self._requests[client_id] = [
            t for t in self._requests[client_id] if t > cutoff
        ]

    async def _global_cleanup(self) -> None:
        current_time = time.time()
        if current_time - self._last_cleanup < self._cleanup_interval:
            return

        async with self._cleanup_lock:
            if current_time - self._last_cleanup < self._cleanup_interval:
                return

            cutoff = current_time - self._window_seconds
            empty_clients: list[str] = []

            for client_id in list(self._requests.keys()):
                self._requests[client_id] = [
                    t for t in self._requests[client_id] if t > cutoff
                ]
                if not self._requests[client_id]:
                    empty_clients.append(client_id)

            for client_id in empty_clients:
                del self._requests[client_id]
                if client_id in self._locks:
                    del self._locks[client_id]

            self._last_cleanup = current_time

    # ------------------------------------------------------------------
    # Public API (RateLimiterInterface)
    # ------------------------------------------------------------------

    async def acquire(self, client_id: str) -> bool:
        await self._global_cleanup()

        async with self._locks[client_id]:
            current_time = time.time()
            self._cleanup_old_requests(client_id, current_time)

            if len(self._requests[client_id]) >= self._max_requests:
                return False

            self._requests[client_id].append(current_time)
            return True

    async def wait_and_acquire(self, client_id: str) -> None:
        while True:
            await self._global_cleanup()

            async with self._locks[client_id]:
                current_time = time.time()
                self._cleanup_old_requests(client_id, current_time)

                if len(self._requests[client_id]) < self._max_requests:
                    self._requests[client_id].append(current_time)
                    return

                oldest_request = min(self._requests[client_id])
                wait_time = oldest_request + self._window_seconds - current_time

            if wait_time > 0:
                await asyncio.sleep(wait_time + 0.01)

    def get_remaining_requests(self, client_id: str) -> int:
        current_time = time.time()
        cutoff = current_time - self._window_seconds
        active = sum(1 for t in self._requests.get(client_id, []) if t > cutoff)
        return max(0, self._max_requests - active)
