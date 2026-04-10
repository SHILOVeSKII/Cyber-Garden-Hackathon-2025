"""Barcode web parser abstraction.

Interface Segregation: minimal interface for barcode lookup.
"""
from abc import ABC, abstractmethod
from typing import Optional


class BarcodeParserInterface(ABC):
    """Abstract barcode parser that can be swapped for any source."""

    @abstractmethod
    async def parse(self, barcode: int) -> Optional[str]:
        """Look up product name by barcode number. Returns None if not found."""
        ...

    @abstractmethod
    async def close(self) -> None:
        """Release any held resources (HTTP sessions, etc.)."""
        ...
