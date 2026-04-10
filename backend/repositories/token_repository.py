"""Refresh token data access.

Single Responsibility: only CRUD for RefreshToken model.
"""
from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.refresh_token import RefreshToken
from backend.repositories.base import BaseRepository


class TokenRepository(BaseRepository):
    """Data access for the RefreshToken model."""

    async def create(
        self, token: str, user_id: int, expires_at: datetime
    ) -> RefreshToken:
        record = RefreshToken(
            token=token, user_id=user_id, expires_at=expires_at
        )
        self.db.add(record)
        await self.db.commit()
        return record

    async def get_valid_token(self, token: str) -> Optional[RefreshToken]:
        result = await self.db.execute(
            select(RefreshToken).where(
                RefreshToken.token == token,
                RefreshToken.is_revoked == False,  # noqa: E712
            )
        )
        return result.scalar_one_or_none()
