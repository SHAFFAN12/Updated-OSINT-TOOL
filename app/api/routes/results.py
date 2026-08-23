from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.core.config import Settings, get_settings
from app.dependencies import get_result_service
from app.schemas.results import ResultItem, ResultsPage
from app.services.result_service import ResultService

router = APIRouter(tags=["results"])


@router.get("/search/{search_id}/results", response_model=ResultsPage)
async def get_search_results(
    search_id: str,
    page: int = Query(1, ge=1),
    page_size: Optional[int] = Query(None, ge=1),
    threat_level: Optional[str] = Query(None, description="Filter by LOW/MEDIUM/HIGH/CRITICAL"),
    source: Optional[str] = Query(None, description="Filter by reddit/telegram/web"),
    result_service: ResultService = Depends(get_result_service),
    settings: Settings = Depends(get_settings),
):
    resolved_page_size = min(page_size or settings.default_page_size, settings.max_page_size)
    return await result_service.get_results(
        search_id,
        page=page,
        page_size=resolved_page_size,
        threat_level=threat_level,
        source=source,
    )


@router.get("/results/{content_id}", response_model=ResultItem)
async def get_single_result(
    content_id: str,
    result_service: ResultService = Depends(get_result_service),
):
    return await result_service.get_single_result(content_id)
