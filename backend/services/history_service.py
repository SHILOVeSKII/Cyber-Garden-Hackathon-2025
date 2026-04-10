"""History service.

Single Responsibility: history business logic.
Dependency Inversion: depends on HistoryRepository.
"""
from typing import Dict, List

from backend.repositories.history_repository import HistoryRepository
from backend.services.interfaces import IHistoryService


class HistoryService(IHistoryService):
    """Concrete history service."""

    def __init__(self, history_repo: HistoryRepository) -> None:
        self._repo = history_repo

    async def save(self, user_id: int, categories: List[str]) -> bool:
        await self._repo.save_batch(user_id, categories)
        return True

    async def get_summary(self, user_id: int) -> Dict[str, int]:
        categories = await self._repo.get_category_counts(user_id)
        saves_count = await self._repo.get_saves_count(user_id)
        categories["total"] = sum(categories.values())
        categories["saves_count"] = saves_count
        return categories
