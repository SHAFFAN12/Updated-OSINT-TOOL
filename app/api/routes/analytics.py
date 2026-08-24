from fastapi import APIRouter, Depends

from app.dependencies import get_analysis_repository, get_content_repository, get_result_service
from app.database.repositories.analysis_repository import AnalysisRepository
from app.database.repositories.content_repository import ContentRepository
from app.schemas.results import AnalyticsOverview
from app.services.result_service import ResultService

router = APIRouter(tags=["analytics"])


@router.get("/analytics/overview", response_model=AnalyticsOverview)
async def get_analytics_overview(
    result_service: ResultService = Depends(get_result_service),
):
    return await result_service.get_analytics_overview()


@router.get("/dashboard/stats")
async def get_dashboard_stats(
    content_repo: ContentRepository = Depends(get_content_repository),
    analysis_repo: AnalysisRepository = Depends(get_analysis_repository),
):
    """Dashboard KPIs in the format the Next.js frontend expects."""
    threat_breakdown = await analysis_repo.threat_level_breakdown()
    normalized = {lvl: threat_breakdown.get(lvl, 0) for lvl in ("LOW", "MEDIUM", "HIGH", "CRITICAL")}

    total_posts = sum(normalized.values())
    suspicious_posts = sum(normalized.get(lvl, 0) for lvl in ("MEDIUM", "HIGH", "CRITICAL"))
    high_threats = normalized.get("HIGH", 0)
    critical_threats = normalized.get("CRITICAL", 0)

    sources_breakdown = await content_repo.source_breakdown()
    languages_breakdown = await content_repo.language_breakdown()

    return {
        "total_posts": total_posts,
        "suspicious_posts": suspicious_posts,
        "high_threats": high_threats,
        "critical_threats": critical_threats,
        "threat_distribution": normalized,
        "sources_breakdown": sources_breakdown,
        "languages_breakdown": languages_breakdown,
    }
