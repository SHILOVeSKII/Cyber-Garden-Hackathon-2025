"""Authentication service implementation.

Single Responsibility: auth business logic only (no SQL, no HTTP).
Dependency Inversion: depends on repository abstractions + security helpers.
Open/Closed: new auth flows can be added via subclassing.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

from fastapi import HTTPException, status

from backend.config import settings
from backend.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    verify_password,
)
from backend.models.user import User
from backend.repositories.user_repository import UserRepository
from backend.repositories.token_repository import TokenRepository
from backend.schemas.auth import UserRegister, UserLogin
from backend.services.interfaces import IAuthService


class AuthService(IAuthService):
    """Concrete auth service backed by SQL repositories."""

    def __init__(
        self,
        user_repo: UserRepository,
        token_repo: TokenRepository,
    ) -> None:
        self._user_repo = user_repo
        self._token_repo = token_repo

    async def register(self, user_data: UserRegister) -> User:
        existing = await self._user_repo.get_by_username(user_data.username)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already registered",
            )
        hashed = get_password_hash(user_data.password)
        return await self._user_repo.create(user_data.username, hashed)

    async def authenticate(self, user_data: UserLogin) -> Optional[User]:
        user = await self._user_repo.get_by_username(user_data.username)
        if not user or not verify_password(user_data.password, user.hashed_password):
            return None
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive",
            )
        return user

    async def create_tokens(self, user: User) -> Tuple[str, str]:
        access = create_access_token(
            data={"sub": str(user.id), "username": user.username}
        )
        refresh = create_refresh_token(data={"sub": str(user.id)})

        expires_at = datetime.now(timezone.utc) + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )
        await self._token_repo.create(refresh, user.id, expires_at)

        return access, refresh

    async def refresh_access_token(self, refresh_token: str) -> str:
        payload = decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token",
            )

        record = await self._token_repo.get_valid_token(refresh_token)
        if not record:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token not found or revoked",
            )
        if record.expires_at < datetime.now(timezone.utc):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token expired",
            )

        user_id = int(payload.get("sub"))
        user = await self._user_repo.get_by_id(user_id)
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive",
            )

        return create_access_token(
            data={"sub": str(user.id), "username": user.username}
        )

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        return await self._user_repo.get_by_id(user_id)
