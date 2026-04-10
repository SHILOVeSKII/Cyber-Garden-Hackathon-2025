"""Central dependency injection providers for FastAPI.

Dependency Inversion: routers only know about abstractions.
All wiring to concrete implementations happens here.
"""
import os
from typing import Optional

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db

# Infrastructure
from backend.infrastructure.rate_limiter.interfaces import RateLimiterInterface
from backend.infrastructure.rate_limiter.sliding_window import SlidingWindowRateLimiter
from backend.infrastructure.openai.interfaces import OpenAIClientInterface
from backend.infrastructure.openai.client import OpenAIClient
from backend.infrastructure.barcode_parser.interfaces import BarcodeParserInterface
from backend.infrastructure.barcode_parser.web_parser import DisaiBarcodeParser

# Repositories
from backend.repositories.user_repository import UserRepository
from backend.repositories.token_repository import TokenRepository
from backend.repositories.history_repository import HistoryRepository

# Services
from backend.services.auth_service import AuthService
from backend.services.barcode_service import BarcodeService
from backend.services.image_service import ImageService
from backend.services.voice_agent_service import VoiceAgentService
from backend.services.history_service import HistoryService

# ---------------------------------------------------------------------------
# Singleton infrastructure instances (created / destroyed via lifespan)
# ---------------------------------------------------------------------------
_rate_limiter: Optional[SlidingWindowRateLimiter] = None
_openai_client: Optional[OpenAIClient] = None
_barcode_parser: Optional[DisaiBarcodeParser] = None


async def init_infrastructure() -> None:
    """Called once at application startup (inside lifespan)."""
    global _rate_limiter, _openai_client, _barcode_parser

    _rate_limiter = SlidingWindowRateLimiter(max_requests=10, window_seconds=1.0)

    api_key = os.getenv("OPENAI_API_KEY", "")
    base_url = "https://api.proxyapi.ru/openai/v1"
    _openai_client = OpenAIClient(api_key=api_key, base_url=base_url)

    _barcode_parser = DisaiBarcodeParser()


async def shutdown_infrastructure() -> None:
    """Called once at application shutdown (inside lifespan)."""
    global _openai_client, _barcode_parser
    if _openai_client:
        await _openai_client.close()
        _openai_client = None
    if _barcode_parser:
        await _barcode_parser.close()
        _barcode_parser = None


# ---------------------------------------------------------------------------
# FastAPI Depends() providers
# ---------------------------------------------------------------------------


def get_rate_limiter() -> RateLimiterInterface:
    assert _rate_limiter is not None, "Rate limiter not initialized"
    return _rate_limiter


def get_openai_client() -> OpenAIClientInterface:
    assert _openai_client is not None, "OpenAI client not initialized"
    return _openai_client


def get_barcode_parser() -> BarcodeParserInterface:
    assert _barcode_parser is not None, "Barcode parser not initialized"
    return _barcode_parser


# --- Repositories (depend on DB session) ---


def get_user_repo(db: AsyncSession = Depends(get_db)) -> UserRepository:
    return UserRepository(db)


def get_token_repo(db: AsyncSession = Depends(get_db)) -> TokenRepository:
    return TokenRepository(db)


def get_history_repo(db: AsyncSession = Depends(get_db)) -> HistoryRepository:
    return HistoryRepository(db)


# --- Services (depend on repos / infra) ---


def get_auth_service(
    user_repo: UserRepository = Depends(get_user_repo),
    token_repo: TokenRepository = Depends(get_token_repo),
) -> AuthService:
    return AuthService(user_repo=user_repo, token_repo=token_repo)


def get_barcode_service(
    openai_client: OpenAIClientInterface = Depends(get_openai_client),
    barcode_parser: BarcodeParserInterface = Depends(get_barcode_parser),
) -> BarcodeService:
    return BarcodeService(openai_client=openai_client, barcode_parser=barcode_parser)


def get_image_service(
    openai_client: OpenAIClientInterface = Depends(get_openai_client),
) -> ImageService:
    return ImageService(openai_client=openai_client)


def get_voice_agent_service(
    openai_client: OpenAIClientInterface = Depends(get_openai_client),
) -> VoiceAgentService:
    return VoiceAgentService(openai_client=openai_client)


def get_history_service(
    history_repo: HistoryRepository = Depends(get_history_repo),
) -> HistoryService:
    return HistoryService(history_repo=history_repo)
