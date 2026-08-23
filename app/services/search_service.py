"""
SearchService — the central orchestrator (see spec sections 1-2, 19).

Depends ONLY on abstractions:
    KeywordProvider, list[Collector], ContentProcessor, AIAnalyzer
and on the three repositories. It never imports a Mock* or Real* class
directly — those are wired up in app/dependencies.py — which is what
lets each team member's real implementation get swapped in later without
touching this file.
"""
from typing import Any, Dict, List

from app.core.config import Settings
from app.core.exceptions import AppError, KeywordServiceError
from app.core.logging import get_logger
from app.database.repositories.analysis_repository import AnalysisRepository
from app.database.repositories.content_repository import ContentRepository
from app.database.repositories.search_repository import SearchRepository
from app.interfaces.analyzer import AIAnalyzer
from app.interfaces.collector import Collector
from app.interfaces.keyword_provider import KeywordProvider
from app.interfaces.processor import ContentProcessor
from app.schemas.search import SearchStatus
from app.services.analysis_service import AnalysisService
from app.services.collection_service import CollectionService
from app.services.keyword_service import KeywordService
from app.services.processing_service import ProcessingService

logger = get_logger(__name__)


class SearchService:
    def __init__(
        self,
        *,
        settings: Settings,
        keyword_provider: KeywordProvider,
        collectors: List[Collector],
        processor: ContentProcessor,
        analyzer: AIAnalyzer,
        search_repo: SearchRepository,
        content_repo: ContentRepository,
        analysis_repo: AnalysisRepository,
    ):
        self._settings = settings
        self._search_repo = search_repo
        self._content_repo = content_repo
        self._analysis_repo = analysis_repo

        self._keyword_service = KeywordService(keyword_provider)
        self._collection_service = CollectionService(collectors)
        self._processing_service = ProcessingService(processor)
        self._analysis_service = AnalysisService(analyzer)

    # ------------------------------------------------------------------
    # Public API used by the routes layer
    # ------------------------------------------------------------------

    async def create_search(self, keyword: str) -> Dict[str, Any]:
        """Create a new search session in PENDING state. Does not run the pipeline."""
        languages = self._settings.target_languages_list
        session = await self._search_repo.create(keyword, languages)
        logger.info("Created search session %s for keyword '%s'", session["_id"], keyword)
        return session

    async def get_status(self, search_id: str) -> Dict[str, Any] | None:
        return await self._search_repo.get(search_id)

    async def run_pipeline(self, search_id: str) -> None:
        """
        Run the full pipeline for a search session. Intended to be
        scheduled as a FastAPI BackgroundTask so POST /search returns
        immediately (see spec section 14).
        """
        try:
            await self._run_pipeline_inner(search_id)
        except AppError as exc:
            logger.error("Pipeline failed for search %s: %s", search_id, exc.message)
            await self._search_repo.update_status(search_id, SearchStatus.FAILED, error=exc.message)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Unexpected pipeline failure for search %s", search_id)
            await self._search_repo.update_status(
                search_id, SearchStatus.FAILED, error="Internal error during pipeline execution"
            )

    # ------------------------------------------------------------------
    # Internal pipeline steps
    # ------------------------------------------------------------------

    async def _run_pipeline_inner(self, search_id: str) -> None:
        session = await self._search_repo.get(search_id)
        if session is None:
            logger.error("run_pipeline called for unknown search_id %s", search_id)
            return

        keyword = session["original_keyword"]

        # STAGE 1: keyword expansion
        await self._search_repo.update_status(search_id, SearchStatus.KEYWORD_EXPANSION)
        try:
            expansion = await self._keyword_service.expand(keyword)
        except KeywordServiceError as exc:
            await self._search_repo.update_status(search_id, SearchStatus.FAILED, error=exc.message)
            return
        await self._search_repo.update_keywords(search_id, expansion.related_terms, expansion.translations)
        all_keywords = expansion.all_keywords()

        # Collection
        await self._search_repo.update_status(search_id, SearchStatus.COLLECTING)
        collection_result = await self._collection_service.collect(all_keywords, search_id)
        for source, status in collection_result.source_status.items():
            await self._search_repo.update_source_status(search_id, source, status)

        content_ids = await self._content_repo.insert_many(search_id, collection_result.contents)
        content_id_map = {
            c.dedupe_key(): cid for c, cid in zip(collection_result.contents, content_ids)
        }
        await self._search_repo.update_statistics(search_id, collected=len(collection_result.contents))

        # Processing / NLP
        await self._search_repo.update_status(search_id, SearchStatus.PROCESSING)
        processed_pairs = await self._processing_service.process_all(collection_result.contents, all_keywords)
        for content, processed in processed_pairs:
            content_id = content_id_map[content.dedupe_key()]
            await self._content_repo.update_processing(content_id, processed)

        relevant_pairs = [(c, p) for c, p in processed_pairs if p.is_relevant and not p.duplicate]
        await self._search_repo.update_statistics(search_id, relevant=len(relevant_pairs))

        # AI Analysis (STAGE 2) — only relevant content
        await self._search_repo.update_status(search_id, SearchStatus.ANALYZING)
        analyzed_pairs = await self._analysis_service.analyze_all(relevant_pairs)
        for content, analysis in analyzed_pairs:
            content_id = content_id_map[content.dedupe_key()]
            await self._analysis_repo.insert(search_id, content_id, analysis)
        await self._search_repo.update_statistics(search_id, analyzed=len(analyzed_pairs))

        # Final status
        statuses = list(collection_result.source_status.values())
        if statuses and all(s == "failed" for s in statuses):
            await self._search_repo.update_status(
                search_id, SearchStatus.FAILED, error="All collectors failed"
            )
        elif any(s == "failed" for s in statuses):
            await self._search_repo.update_status(search_id, SearchStatus.PARTIAL)
        else:
            await self._search_repo.update_status(search_id, SearchStatus.COMPLETED)

        logger.info("Pipeline finished for search %s", search_id)
