"""History data access.

Single Responsibility: only CRUD for History model.
"""
import uuid
from typing import Dict, List

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.history import History
from backend.repositories.base import BaseRepository


class HistoryRepository(BaseRepository):
    """Data access for the History model."""

    async def save_batch(self, user_id: int, categories: List[str]) -> str:
        """Save a batch of categories and return the batch_id."""
        batch_id = str(uuid.uuid4())
        for category in categories:
            entry = History(
                user_id=user_id, category=category, batch_id=batch_id
            )
            self.db.add(entry)
        await self.db.flush()
        return batch_id

    async def get_category_counts(self, user_id: int) -> Dict[str, int]:
        """Return {category: count} for a user."""
        result = await self.db.execute(
            select(History.category, func.count(History.id))
            .where(History.user_id == user_id)
            .group_by(History.category)
        )
        return {row[0]: row[1] for row in result.fetchall()}

    async def get_saves_count(self, user_id: int) -> int:
        """Return the number of unique save batches for a user."""
        result = await self.db.execute(
            select(func.count(func.distinct(History.batch_id))).where(
                History.user_id == user_id
            )
        )
        return result.scalar() or 0
