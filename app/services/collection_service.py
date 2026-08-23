"""
Collection orchestration.

Runs all configured collectors (Reddit, Telegram, Web, ...) CONCURRENTLY
and isolates failures per-collector: one collector failing must never
prevent successful results from the others being processed.
"""
import asyncio
from dataclasses import dataclass, field
from typing import Dict, List

from app.core.exceptions import CollectorError
from app.core.logging import get_logger
from app.interfaces.collector import Collector
from app.schemas.content import NormalizedContent

logger = get_logger(__name__)


@dataclass
class CollectionResult:
    contents: List[NormalizedContent] = field(default_factory=list)
    source_status: Dict[str, str] = field(default_factory=dict)  # source -> "success" | "failed"


class CollectionService:
    def __init__(self, collectors: List[Collector]):
        self._collectors = collectors

    async def _run_one(self, collector: Collector, keywords: List[str], search_id: str):
        try:
            items = await collector.search(keywords, search_id)
            return collector.source.value, "success", items
        except CollectorError as exc:
            logger.error("Collector %s failed: %s", collector.source.value, exc.message)
            return collector.source.value, "failed", []
        except Exception as exc:  # noqa: BLE001
            logger.exception("Collector %s raised an unexpected error", collector.source.value)
            return collector.source.value, "failed", []

    async def collect(self, keywords: List[str], search_id: str) -> CollectionResult:
        tasks = [self._run_one(c, keywords, search_id) for c in self._collectors]
        outcomes = await asyncio.gather(*tasks)

        result = CollectionResult()
        for source, status, items in outcomes:
            result.source_status[source] = status
            result.contents.extend(items)

        logger.info(
            "Collection complete for search %s: %d items, status=%s",
            search_id,
            len(result.contents),
            result.source_status,
        )
        return result
