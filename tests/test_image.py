"""
Tests for image processing endpoints with mocked external calls.
"""
import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient
import io


pytestmark = pytest.mark.asyncio


def create_test_image() -> bytes:
    """Create a minimal valid PNG image for testing."""
    return bytes(
        [
            0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A,
            0x00, 0x00, 0x00, 0x0D, 0x49, 0x48, 0x44, 0x52,
            0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x01,
            0x08, 0x02, 0x00, 0x00, 0x00, 0x90, 0x77, 0x53,
            0xDE, 0x00, 0x00, 0x00, 0x0C, 0x49, 0x44, 0x41,
            0x54, 0x08, 0xD7, 0x63, 0xF8, 0xFF, 0xFF, 0x3F,
            0x00, 0x05, 0xFE, 0x02, 0xFE, 0xDC, 0xCC, 0x59,
            0xE7, 0x00, 0x00, 0x00, 0x00, 0x49, 0x45, 0x4E,
            0x44, 0xAE, 0x42, 0x60, 0x82,
        ]
    )


class TestAnalyzeWaste:
    """Tests for POST /analyze_waste endpoint."""

    async def test_analyze_waste_success(self, async_client: AsyncClient):
        """Test waste analysis with mocked OpenAI response."""
        mock_result = {
            "success": True,
            "data": {
                "params": {
                    "plastic_bottle": "recyclable plastic",
                    "cap": "recyclable plastic",
                },
                "steps": {
                    "1": "Remove the cap",
                    "2": "Rinse the bottle",
                    "3": "Place in recycling bin",
                },
            },
        }

        with patch(
            "backend.services.image_service.ImageService.analyze_waste",
            new_callable=AsyncMock,
            return_value=mock_result,
        ):
            image_data = create_test_image()
            files = {"file": ("test.png", io.BytesIO(image_data), "image/png")}

            response = await async_client.post("/analyze_waste", files=files)

            assert response.status_code == 200
            data = response.json()
            assert "params" in data
            assert "steps" in data

    async def test_analyze_waste_invalid_file_type(self, async_client: AsyncClient):
        """Test that invalid file types are rejected."""
        files = {"file": ("test.txt", io.BytesIO(b"text content"), "text/plain")}

        response = await async_client.post("/analyze_waste", files=files)

        assert response.status_code == 400
        assert "Неподдерживаемый тип файла" in response.json()["detail"]

    async def test_analyze_waste_processing_error(self, async_client: AsyncClient):
        """Test handling of processing errors."""
        mock_result = {"success": False, "error": "Failed to analyze image"}

        with patch(
            "backend.services.image_service.ImageService.analyze_waste",
            new_callable=AsyncMock,
            return_value=mock_result,
        ):
            image_data = create_test_image()
            files = {"file": ("test.png", io.BytesIO(image_data), "image/png")}

            response = await async_client.post("/analyze_waste", files=files)

            assert response.status_code == 500

    async def test_analyze_waste_jpeg(self, async_client: AsyncClient):
        """Test that JPEG files are accepted."""
        mock_result = {"success": True, "data": {"params": {}, "steps": {}}}

        with patch(
            "backend.services.image_service.ImageService.analyze_waste",
            new_callable=AsyncMock,
            return_value=mock_result,
        ):
            jpeg_data = bytes([0xFF, 0xD8, 0xFF, 0xE0]) + b"\x00" * 100
            files = {"file": ("test.jpg", io.BytesIO(jpeg_data), "image/jpeg")}

            response = await async_client.post("/analyze_waste", files=files)

            assert response.status_code == 200


class TestDetectBarcode:
    """Tests for POST /detect_barcode endpoint."""

    async def test_detect_barcode_success(self, async_client: AsyncClient):
        """Test barcode detection with mocked response."""
        mock_result = {"success": True, "barcode": "4600000000001"}

        with patch(
            "backend.services.image_service.ImageService.detect_barcode",
            new_callable=AsyncMock,
            return_value=mock_result,
        ):
            image_data = create_test_image()
            files = {"file": ("test.png", io.BytesIO(image_data), "image/png")}

            response = await async_client.post("/detect_barcode", files=files)

            assert response.status_code == 200
            data = response.json()
            assert data["barcode"] == "4600000000001"

    async def test_detect_barcode_not_found(self, async_client: AsyncClient):
        """Test when barcode is not found in image."""
        mock_result = {"success": False, "error": "No barcode found"}

        with patch(
            "backend.services.image_service.ImageService.detect_barcode",
            new_callable=AsyncMock,
            return_value=mock_result,
        ):
            image_data = create_test_image()
            files = {"file": ("test.png", io.BytesIO(image_data), "image/png")}

            response = await async_client.post("/detect_barcode", files=files)

            assert response.status_code == 404
            data = response.json()
            assert data["detail"]["code"] == "BARCODE_NOT_FOUND"

    async def test_detect_barcode_invalid_file_type(self, async_client: AsyncClient):
        """Test that invalid file types are rejected."""
        files = {"file": ("test.pdf", io.BytesIO(b"pdf content"), "application/pdf")}

        response = await async_client.post("/detect_barcode", files=files)

        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "INVALID_FILE_TYPE"

    async def test_detect_barcode_webp(self, async_client: AsyncClient):
        """Test that WebP files are accepted."""
        mock_result = {"success": True, "barcode": "1234567890123"}

        with patch(
            "backend.services.image_service.ImageService.detect_barcode",
            new_callable=AsyncMock,
            return_value=mock_result,
        ):
            webp_data = b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 100
            files = {"file": ("test.webp", io.BytesIO(webp_data), "image/webp")}

            response = await async_client.post("/detect_barcode", files=files)

            assert response.status_code == 200

    async def test_detect_barcode_gif(self, async_client: AsyncClient):
        """Test that GIF files are accepted."""
        mock_result = {"success": True, "barcode": "9876543210987"}

        with patch(
            "backend.services.image_service.ImageService.detect_barcode",
            new_callable=AsyncMock,
            return_value=mock_result,
        ):
            gif_data = b"GIF89a" + b"\x00" * 100
            files = {"file": ("test.gif", io.BytesIO(gif_data), "image/gif")}

            response = await async_client.post("/detect_barcode", files=files)

            assert response.status_code == 200
