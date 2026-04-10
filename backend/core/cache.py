"""Generic async-safe in-memory cache."""
import asyncio
from typing import Any, Dict, Optional


class AsyncCache:
    """
    Thread/coroutine-safe in-memory cache with double-check locking.

    Single Responsibility: Only caching logic.
    Open/Closed: Can be subclassed to add TTL, LRU eviction, etc.
    """

    def __init__(self) -> None:
        self._store: Dict[str, Any] = {}
        self._lock = asyncio.Lock()

    def get(self, key: str) -> Optional[Any]:
        """Non-blocking cache read (safe for coroutines sharing the loop)."""
        return self._store.get(key)

    async def get_or_set(self, key: str, factory) -> Any:
        """
        Return cached value or call *factory* (async callable) to produce,
        store, and return the value.  Uses double-check locking.
        """
        value = self._store.get(key)
        if value is not None:
            return value

        async with self._lock:
            # Double-check after acquiring lock
            value = self._store.get(key)
            if value is not None:
                return value
            value = await factory()
            self._store[key] = value
            return value

    def set(self, key: str, value: Any) -> None:
        self._store[key] = value

    def clear(self) -> None:
        self._store.clear()

    def __contains__(self, key: str) -> bool:
        return key in self._store
