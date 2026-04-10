"""Barcode router -- thin controller, delegates to BarcodeService.

Rate limiting is enforced via Depends(check_rate_limit), analogous to JWT auth.
"""
from fastapi import APIRouter, Depends

from backend.dependencies import get_barcode_service
from backend.middleware.rate_limit import check_rate_limit
from backend.schemas.barcode import ProductDescRequest, DisposalRequest
from backend.services.barcode_service import BarcodeService

router = APIRouter(tags=["barcode"])


@router.get("/parse_barcode/{barcode}")
async def parse_barcode_route(
    barcode: int,
    service: BarcodeService = Depends(get_barcode_service),
):
    return await service.parse_barcode_web(barcode)


@router.get("/parse_barcode_llm/{barcode}")
async def parse_barcode_llm_route(
    barcode: int,
    _ip: str = Depends(check_rate_limit),
    service: BarcodeService = Depends(get_barcode_service),
):
    """Alternative product name lookup via LLM web search."""
    return await service.parse_barcode_llm(barcode)


@router.post("/parse_waste")
async def parse_waste_route(
    body: ProductDescRequest,
    _ip: str = Depends(check_rate_limit),
    service: BarcodeService = Depends(get_barcode_service),
):
    return await service.parse_waste(body.product_desc)


@router.post("/disposal_instructions")
async def disposal_instructions_route(
    body: DisposalRequest,
    _ip: str = Depends(check_rate_limit),
    service: BarcodeService = Depends(get_barcode_service),
):
    return await service.generate_disposal_instructions(body.name, body.params)
