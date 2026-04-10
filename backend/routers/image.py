"""Image router -- thin controller, delegates to ImageService.

Rate limiting is enforced via Depends(check_rate_limit).
"""
import base64

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File

from backend.dependencies import get_image_service
from backend.middleware.rate_limit import check_rate_limit
from backend.services.image_service import ImageService

router = APIRouter(tags=["image"])

ALLOWED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/gif", "image/webp"]


@router.post("/analyze_waste")
async def analyze_waste_route(
    file: UploadFile = File(...),
    _ip: str = Depends(check_rate_limit),
    service: ImageService = Depends(get_image_service),
):
    """Analyze a waste photo and return components + disposal steps."""
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Неподдерживаемый тип файла: {file.content_type}. "
                f"Разрешены: {', '.join(ALLOWED_IMAGE_TYPES)}"
            ),
        )

    contents = await file.read()
    image_base64 = base64.b64encode(contents).decode("utf-8")

    result = await service.analyze_waste(image_base64)
    if not result["success"]:
        raise HTTPException(
            status_code=500,
            detail=result.get("error", "Ошибка анализа изображения"),
        )
    return result["data"]


@router.post("/detect_barcode")
async def detect_barcode_route(
    file: UploadFile = File(...),
    _ip: str = Depends(check_rate_limit),
    service: ImageService = Depends(get_image_service),
):
    """Detect a barcode in a photo and return its number."""
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_FILE_TYPE",
                "message": (
                    f"Неподдерживаемый тип файла: {file.content_type}. "
                    f"Разрешены: {', '.join(ALLOWED_IMAGE_TYPES)}"
                ),
            },
        )

    contents = await file.read()
    image_base64 = base64.b64encode(contents).decode("utf-8")

    result = await service.detect_barcode(image_base64)
    if not result["success"]:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "BARCODE_NOT_FOUND",
                "message": result.get("error", "Штрихкод не найден на изображении"),
            },
        )
    return {"barcode": result["barcode"]}
