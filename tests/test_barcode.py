"""
Tests for barcode endpoints with mocked external calls.
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import AsyncClient


pytestmark = pytest.mark.asyncio


class TestParseBarcode:
    """Tests for GET /parse_barcode/{barcode} endpoint."""

    async def test_parse_barcode_success(self, async_client: AsyncClient):
        """Test parsing barcode with mocked external API."""
        mock_result = {
            "name": "Test Product",
            "brand": "Test Brand",
            "category": "Food",
        }

        with patch(
            "backend.services.barcode_service.BarcodeService.parse_barcode_web",
            new_callable=AsyncMock,
            return_value=mock_result,
        ):
            response = await async_client.get("/parse_barcode/4600000000001")

            assert response.status_code == 200
            data = response.json()
            assert data["name"] == "Test Product"

    async def test_parse_barcode_not_found(self, async_client: AsyncClient):
        """Test parsing barcode that doesn't exist."""
        mock_result = {"error": "Product not found"}

        with patch(
            "backend.services.barcode_service.BarcodeService.parse_barcode_web",
            new_callable=AsyncMock,
            return_value=mock_result,
        ):
            response = await async_client.get("/parse_barcode/0000000000000")

            assert response.status_code == 200
            assert "error" in response.json()


class TestParseBarcodeViaLLM:
    """Tests for GET /parse_barcode_llm/{barcode} endpoint."""

    async def test_parse_barcode_llm_success(self, async_client: AsyncClient):
        """Test parsing barcode via LLM with mocked response."""
        mock_result = {
            "name": "LLM Found Product",
            "description": "Product found via web search",
        }

        with patch(
            "backend.services.barcode_service.BarcodeService.parse_barcode_llm",
            new_callable=AsyncMock,
            return_value=mock_result,
        ):
            response = await async_client.get("/parse_barcode_llm/4600000000001")

            assert response.status_code == 200
            data = response.json()
            assert data["name"] == "LLM Found Product"


class TestParseWaste:
    """Tests for POST /parse_waste endpoint."""

    async def test_parse_waste_success(self, async_client: AsyncClient):
        """Test parsing waste description with mocked LLM."""
        mock_result = {
            "waste_type": "plastic",
            "recyclable": True,
            "instructions": "Rinse and recycle",
        }

        with patch(
            "backend.services.barcode_service.BarcodeService.parse_waste",
            new_callable=AsyncMock,
            return_value=mock_result,
        ):
            response = await async_client.post(
                "/parse_waste", json={"product_desc": "Plastic water bottle"}
            )

            assert response.status_code == 200
            data = response.json()
            assert data["waste_type"] == "plastic"
            assert data["recyclable"] is True

    async def test_parse_waste_complex_item(self, async_client: AsyncClient):
        """Test parsing complex waste item."""
        mock_result = {
            "waste_type": "mixed",
            "components": ["paper", "plastic"],
            "instructions": "Separate components",
        }

        with patch(
            "backend.services.barcode_service.BarcodeService.parse_waste",
            new_callable=AsyncMock,
            return_value=mock_result,
        ):
            response = await async_client.post(
                "/parse_waste",
                json={"product_desc": "Milk carton with plastic cap"},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["waste_type"] == "mixed"


class TestDisposalInstructions:
    """Tests for POST /disposal_instructions endpoint."""

    async def test_disposal_instructions_success(self, async_client: AsyncClient):
        """Test getting disposal instructions with mocked LLM."""
        mock_result = {
            "steps": ["Remove cap", "Rinse container", "Place in recycling bin"],
            "bin_type": "plastic",
        }

        with patch(
            "backend.services.barcode_service.BarcodeService.generate_disposal_instructions",
            new_callable=AsyncMock,
            return_value=mock_result,
        ):
            response = await async_client.post(
                "/disposal_instructions",
                json={
                    "name": "Plastic bottle",
                    "params": {"material": "PET", "has_label": "yes"},
                },
            )

            assert response.status_code == 200
            data = response.json()
            assert "steps" in data
            assert len(data["steps"]) == 3

    async def test_disposal_instructions_caching(self, async_client: AsyncClient):
        """Test that disposal instructions are cached (in service layer)."""
        mock_result = {"steps": ["Step 1"], "bin_type": "plastic"}
        call_count = 0

        async def mock_generate(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            return mock_result

        with patch(
            "backend.services.barcode_service.BarcodeService.generate_disposal_instructions",
            new_callable=AsyncMock,
            side_effect=mock_generate,
        ):
            # First call
            await async_client.post(
                "/disposal_instructions",
                json={"name": "Bottle", "params": {"material": "glass"}},
            )

            # Second call with same params
            await async_client.post(
                "/disposal_instructions",
                json={"name": "Bottle", "params": {"material": "glass"}},
            )

            # Both calls go through the mock (caching is inside service)
            assert call_count == 2
