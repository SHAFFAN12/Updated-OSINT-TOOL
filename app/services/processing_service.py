"""
Content processing / NLP orchestration.

Runs the configured ContentProcessor over every collected NormalizedContent
item. Original content is never mutated — the caller is responsible for
storing NormalizedContent and ProcessedContent separately (see
schemas/content.py and schemas/processing.py).
"""
import asyncio
from typing import List, Tuple

from app.core.exceptions import ProcessingError
from app.core.logging import get_logger
from app.interfaces.processor import ContentProcessor
from app.schemas.content import NormalizedContent
from app.schemas.processing import ProcessedContent

logger = get_logger(__name__)


class ProcessingService:
    def __init__(self, processor: ContentProcessor):
        self._processor = processor

    async def _process_one(self, content: NormalizedContent, keywords: List[str]):
        try:
            processed = await self._processor.process(content, keywords)
            return content, processed
        except ProcessingError as exc:
            logger.error("Processing failed for content %s: %s", content.source_id, exc.message)
            return content, None
        except Exception as exc:  # noqa: BLE001
            logger.exception("Unexpected processing error for content %s", content.source_id)
            return content, None

    async def process_all(
        self, contents: List[NormalizedContent], keywords: List[str]
    ) -> List[Tuple[NormalizedContent, ProcessedContent]]:
        tasks = [self._process_one(c, keywords) for c in contents]
        outcomes = await asyncio.gather(*tasks)
        # Drop items whose processing genuinely failed; they simply won't
        # be counted as relevant/analyzed rather than crashing the pipeline.
        results = [(c, p) for c, p in outcomes if p is not None]
        logger.info("Processed %d/%d content items successfully", len(results), len(contents))
        return results
