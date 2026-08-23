from fastapi import APIRouter, Depends

from app.dependencies import get_result_service
from app.schemas.results import AnalyticsOverview
from app.services.result_service import ResultService

router = APIRouter(tags=["analytics"])


@router.get("/analytics/overview", response_model=AnalyticsOverview)
async def get_analytics_overview(
    result_service: ResultService = Depends(get_result_service),
):
    return await result_service.get_analytics_overview()
