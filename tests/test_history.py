"""
Tests for history endpoints.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict

from backend.models.user import User
from backend.models.history import History


pytestmark = pytest.mark.asyncio


class TestSaveHistory:
    """Tests for POST /history/save-history endpoint."""
    
    async def test_save_history_success(
        self, async_client: AsyncClient, test_user: User, auth_headers: Dict[str, str]
    ):
        """Test saving history with authentication."""
        # categories is expected as JSON body (List[str])
        response = await async_client.post(
            "/history/save-history",
            json=["plastic", "paper", "glass"],
            headers=auth_headers
        )
        
        assert response.status_code == 200
        assert response.json() is True
    
    async def test_save_history_single_category(
        self, async_client: AsyncClient, test_user: User, auth_headers: Dict[str, str]
    ):
        """Test saving single category."""
        response = await async_client.post(
            "/history/save-history",
            json=["metal"],
            headers=auth_headers
        )
        
        assert response.status_code == 200
        assert response.json() is True
    
    async def test_save_history_unauthorized(self, async_client: AsyncClient):
        """Test saving history without authentication returns 403."""
        response = await async_client.post(
            "/history/save-history",
            json=["plastic"]
        )
        
        assert response.status_code == 403


class TestGetHistory:
    """Tests for GET /history endpoint."""
    
    async def test_get_history_empty(
        self, async_client: AsyncClient, test_user: User, auth_headers: Dict[str, str]
    ):
        """Test getting empty history."""
        response = await async_client.get(
            "/history",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["saves_count"] == 0
    
    async def test_get_history_with_data(
        self, async_client: AsyncClient, test_user: User, auth_headers: Dict[str, str]
    ):
        """Test getting history after saving categories."""
        # Save some categories first (plastic twice, paper once)
        await async_client.post(
            "/history/save-history",
            json=["plastic", "plastic", "paper"],
            headers=auth_headers
        )
        
        # Get history
        response = await async_client.get(
            "/history",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["plastic"] == 2
        assert data["paper"] == 1
        assert data["total"] == 3
        assert data["saves_count"] == 1
    
    async def test_get_history_multiple_saves(
        self, async_client: AsyncClient, test_user: User, auth_headers: Dict[str, str]
    ):
        """Test history counts multiple save operations."""
        # Save twice
        await async_client.post(
            "/history/save-history",
            json=["glass"],
            headers=auth_headers
        )
        await async_client.post(
            "/history/save-history",
            json=["metal"],
            headers=auth_headers
        )
        
        response = await async_client.get(
            "/history",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["saves_count"] == 2
    
    async def test_get_history_unauthorized(self, async_client: AsyncClient):
        """Test getting history without authentication returns 403."""
        response = await async_client.get("/history")
        
        assert response.status_code == 403
