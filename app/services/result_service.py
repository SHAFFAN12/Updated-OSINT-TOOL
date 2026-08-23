"""
ResultService — transforms internal MongoDB documents into the clean API
response shapes the Next.js frontend consumes (spec section 12).

Also responsible for pagination/filtering of results and the analytics
overview endpoint.
"""
from typing import Any, Dict, List, Optional

from app.core.exceptions import ContentNotFoundError, SearchNotFoundError
from app.core.logging import get_logger
from app.database.repositories.analysis_repository import AnalysisRepository
from app.database.repositories.content_repository import ContentRepository
from app.database.repositories.search_repository import SearchRepository
from app.schemas.results import AnalyticsOverview, ResultItem, ResultsPage
from app.schemas.search import (
    SearchStatistics,
    SearchStatusResponse,
    SourceStatus,
)

logger = get_logger(__name__)


def _to_result_item(content_doc: Dict[str, Any], analysis_doc: Optional[Dict[str, Any]]) -> ResultItem:
    processing = content_doc.get("processing") or {}
    return ResultItem(
        content_id=content_doc["_id"],
        source=content_doc["source"],
        author=content_doc.get("author"),
        title=content_doc.get("title"),
        content=content_doc["content"],  # ORIGINAL content, never AI-modified
        url=content_doc["url"],
        published_at=content_doc.get("published_at"),
        language=processing.get("language"),
        matched_keywords=processing.get("matched_keywords", []),
        threat_level=(analysis_doc or {}).get("threat_level"),
        confidence=(analysis_doc or {}).get("confidence"),
        summary=(analysis_doc or {}).get("summary"),
        meaning=(analysis_doc or {}).get("meaning"),
        reason=(analysis_doc or {}).get("reason"),
        indicators=(analysis_doc or {}).get("indicators", []),
        recommendation=(analysis_doc or {}).get("recommendation"),
        analysis_model=(analysis_doc or {}).get("model"),
    )


class ResultService:
    def __init__(
        self,
        search_repo: SearchRepository,
        content_repo: ContentRepository,
        analysis_repo: AnalysisRepository,
    ):
        self._search_repo = search_repo
        self._content_repo = content_repo
        self._analysis_repo = analysis_repo

    async def get_search_status(self, search_id: str) -> SearchStatusResponse:
        session = await self._search_repo.get(search_id)
        if session is None:
            raise SearchNotFoundError(f"Search '{search_id}' not found")

        return SearchStatusResponse(
            search_id=session["_id"],
            keyword=session["original_keyword"],
            status=session["status"],
            related_terms=session.get("related_terms", []),
            languages=session.get("languages", []),
            statistics=SearchStatistics(**session.get("statistics", {})),
            source_status=SourceStatus(**session.get("source_status", {})),
            error=session.get("error"),
            created_at=session.get("created_at"),
            completed_at=session.get("completed_at"),
        )

    async def get_results(
        self,
        search_id: str,
        *,
        page: int = 1,
        page_size: int = 20,
        threat_level: Optional[str] = None,
        source: Optional[str] = None,
    ) -> ResultsPage:
        session = await self._search_repo.get(search_id)
        if session is None:
            raise SearchNotFoundError(f"Search '{search_id}' not found")

        relevant_docs = await self._content_repo.list_by_search(search_id, relevant_only=True, skip=0, limit=100_000)
        analyses = await self._analysis_repo.list_by_search(search_id)
        analysis_by_content = {a["content_id"]: a for a in analyses}

        items = [_to_result_item(doc, analysis_by_content.get(doc["_id"])) for doc in relevant_docs]

        if threat_level:
            items = [i for i in items if i.threat_level == threat_level]
        if source:
            items = [i for i in items if i.source == source]

        total = len(items)
        start = (page - 1) * page_size
        end = start + page_size
        page_items = items[start:end]

        return ResultsPage(
            items=page_items,
            page=page,
            page_size=page_size,
            total=total,
            has_next=end < total,
        )

    async def get_single_result(self, content_id: str) -> ResultItem:
        content_doc = await self._content_repo.get(content_id)
        if content_doc is None:
            raise ContentNotFoundError(f"Content '{content_id}' not found")
        analysis_doc = await self._analysis_repo.get_by_content(content_id)
        return _to_result_item(content_doc, analysis_doc)

    async def get_analytics_overview(self) -> AnalyticsOverview:
        total_searches = await self._search_repo.count_all()
        total_collected = await self._content_repo.count_all()
        total_relevant = await self._content_repo.count_relevant_all()
        total_analyzed = await self._analysis_repo.count_all()
        threat_breakdown = await self._analysis_repo.threat_level_breakdown()
        source_breakdown = await self._content_repo.source_breakdown()

        return AnalyticsOverview(
            total_searches=total_searches,
            total_content_collected=total_collected,
            total_relevant_content=total_relevant,
            total_analyzed=total_analyzed,
            threat_level_breakdown=threat_breakdown,
            source_breakdown=source_breakdown,
        )
