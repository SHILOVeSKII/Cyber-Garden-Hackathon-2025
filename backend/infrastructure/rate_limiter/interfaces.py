"""Rate limiter abstraction.

Interface Segregation: minimal interface for rate limiting.
"""
from abc import ABC, abstractmethod


class RateLimiterInterface(ABC):
    """Abstract rate limiter that can be swapped for any implementation."""

    @abstractmethod
    async def acquire(self, client_id: str) -> bool:
        """Try to acquire a request slot. Returns True if allowed."""
        ...

    @abstractmethod
    async def wait_and_acquire(self, client_id: str) -> None:
        """Block until a request slot becomes available."""
        ...
