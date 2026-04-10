"""Base repository abstraction.

Single Responsibility: data access only.
Dependency Inversion: higher layers depend on this abstraction.
"""
from sqlalchemy.ext.asyncio import AsyncSession


class BaseRepository:
    """Base class for all repositories -- holds the DB session."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
