"""
Test configuration and fixtures for the FastAPI backend tests.
"""
import os

# Set dummy environment variables BEFORE importing any source modules
# This prevents RuntimeError from OpenAI client initialization
os.environ.setdefault("OPENAI_API_KEY", "test-dummy-key-for-testing")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")

import asyncio
import pytest
from typing import AsyncGenerator, Dict
from unittest.mock import AsyncMock, MagicMock
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database import Base, get_db
from backend.main import app
from backend.models.user import User
from backend.models.history import History
from backend.models.refresh_token import RefreshToken
from backend.core.security import get_password_hash, create_access_token

# DI overrides for infrastructure
from backend import dependencies as deps


# Test database URL - SQLite in-memory for isolation
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

# Create test engine with StaticPool for SQLite in-memory
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

# Test session factory
TestSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
async def test_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Create a fresh database for each test.
    Yields an async session and cleans up after.
    """
    # Create all tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Create session
    async with TestSessionLocal() as session:
        yield session

    # Drop all tables after test
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


def _create_mock_openai_client():
    """Create a mock OpenAI client for tests."""
    mock = MagicMock()
    mock.chat_completion = AsyncMock(return_value="mock response")
    mock.web_search = AsyncMock(return_value="mock response")
    mock.vision = AsyncMock(return_value="mock response")
    mock.transcribe_audio = AsyncMock(return_value="mock transcription")
    mock.chat_completion_stream = AsyncMock()
    mock.close = AsyncMock()
    return mock


def _create_mock_barcode_parser():
    """Create a mock barcode parser for tests."""
    mock = MagicMock()
    mock.parse = AsyncMock(return_value=None)
    mock.close = AsyncMock()
    return mock


def _create_mock_rate_limiter():
    """Create a mock rate limiter that always allows requests."""
    mock = MagicMock()
    mock.acquire = AsyncMock(return_value=True)
    mock.wait_and_acquire = AsyncMock()
    return mock


@pytest.fixture(scope="function")
async def async_client(test_db: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """
    Create an async HTTP client for testing FastAPI endpoints.
    Overrides the database dependency and infrastructure singletons.
    """
    async def override_get_db():
        yield test_db

    # Override DB
    app.dependency_overrides[get_db] = override_get_db

    # Override infrastructure singletons so DI chain doesn't fail
    mock_openai = _create_mock_openai_client()
    mock_parser = _create_mock_barcode_parser()
    mock_limiter = _create_mock_rate_limiter()

    app.dependency_overrides[deps.get_openai_client] = lambda: mock_openai
    app.dependency_overrides[deps.get_barcode_parser] = lambda: mock_parser
    app.dependency_overrides[deps.get_rate_limiter] = lambda: mock_limiter

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
async def test_user(test_db: AsyncSession) -> User:
    """
    Create a test user in the database.
    Returns the User object.
    """
    hashed_password = get_password_hash("testpassword123")
    user = User(
        username="testuser",
        hashed_password=hashed_password,
        is_active=True,
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest.fixture(scope="function")
async def inactive_user(test_db: AsyncSession) -> User:
    """
    Create an inactive test user in the database.
    """
    hashed_password = get_password_hash("testpassword123")
    user = User(
        username="inactiveuser",
        hashed_password=hashed_password,
        is_active=False,
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest.fixture(scope="function")
def auth_headers(test_user: User) -> Dict[str, str]:
    """
    Generate authentication headers with a valid JWT token.
    """
    access_token = create_access_token(
        data={"sub": str(test_user.id), "username": test_user.username}
    )
    return {"Authorization": f"Bearer {access_token}"}


@pytest.fixture(scope="function")
async def authenticated_client(
    async_client: AsyncClient, auth_headers: Dict[str, str]
) -> AsyncClient:
    """
    Return an async client with authentication headers set.
    """
    async_client.headers.update(auth_headers)
    return async_client
