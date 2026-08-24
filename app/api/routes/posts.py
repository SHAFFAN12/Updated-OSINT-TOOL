"""
GET /posts — returns all analyzed content across all searches with optional
filters for source, threat_level, language, and keyword search.

This adapter route lets the Next.js frontend fetch posts without needing
a search_id (unlike /search/{id}/results).
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, Query

from app.dependencies import get_content_repository, get_analysis_repository
from app.database.repositories.analysis_repository import AnalysisRepository
from app.database.repositories.content_repository import ContentRepository
from app.schemas.results import ResultItem

router = APIRouter(tags=["posts"])


@router.get("/posts", response_model=List[ResultItem])
async def list_posts(
    source: Optional[str] = Query(None, description="Filter by reddit/telegram/web"),
    threat_level: Optional[str] = Query(None, description="Filter by LOW/MEDIUM/HIGH/CRITICAL"),
    language: Optional[str] = Query(None, description="Filter by detected language code"),
    search: Optional[str] = Query(None, description="Keyword search within content"),
    limit: int = Query(100, ge=1, le=500),
    content_repo: ContentRepository = Depends(get_content_repository),
    analysis_repo: AnalysisRepository = Depends(get_analysis_repository),
):
    docs = await content_repo.list_all(
        relevant_only=True,
        source=source,
        language=language,
        search=search,
        limit=limit,
    )

    content_ids = [d["_id"] for d in docs]
    analyses = await analysis_repo.get_by_content_ids(content_ids)

    results = []
    for doc in docs:
        analysis = analyses.get(doc["_id"])
        if threat_level and (analysis is None or analysis.get("threat_level") != threat_level):
            continue
        processing = doc.get("processing") or {}
        results.append(ResultItem(
            content_id=doc["_id"],
            source=doc["source"],
            author=doc.get("author"),
            title=doc.get("title"),
            content=doc["content"],
            url=doc["url"],
            published_at=doc.get("published_at"),
            language=processing.get("language"),
            matched_keywords=processing.get("matched_keywords", []),
            threat_level=(analysis or {}).get("threat_level"),
            confidence=(analysis or {}).get("confidence"),
            summary=(analysis or {}).get("summary"),
            meaning=(analysis or {}).get("meaning"),
            reason=(analysis or {}).get("reason"),
            indicators=(analysis or {}).get("indicators", []),
            recommendation=(analysis or {}).get("recommendation"),
            analysis_model=(analysis or {}).get("model"),
        ))

    return results
