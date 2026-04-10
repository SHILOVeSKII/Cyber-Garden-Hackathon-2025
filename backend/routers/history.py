"""History router -- thin controller, delegates to HistoryService."""
from typing import Dict, List

from fastapi import APIRouter, Depends

from backend.dependencies import get_history_service
from backend.middleware.auth import get_current_active_user
from backend.models.user import User
from backend.services.history_service import HistoryService

router = APIRouter(prefix="/history", tags=["history"])


@router.post("/save-history", response_model=bool)
async def save_history(
    categories: List[str],
    current_user: User = Depends(get_current_active_user),
    service: HistoryService = Depends(get_history_service),
) -> bool:
    """Save waste categories to user history."""
    return await service.save(current_user.id, categories)


@router.get("", response_model=Dict[str, int])
async def get_history(
    current_user: User = Depends(get_current_active_user),
    service: HistoryService = Depends(get_history_service),
) -> Dict[str, int]:
    """Get aggregated category counts for the current user."""
    return await service.get_summary(current_user.id)
