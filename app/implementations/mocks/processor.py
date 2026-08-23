"""
Mock ContentProcessor — lightweight deterministic stand-in for the real
NLP layer (language detection, cleaning, dedupe, relevance filtering).
"""
import asyncio
import re
from typing import List

from app.core.logging import get_logger
from app.interfaces.processor import ContentProcessor
from app.schemas.content import NormalizedContent
from app.schemas.processing import ProcessedContent

logger = get_logger(__name__)

_WHITESPACE_RE = re.compile(r"\s+")


class MockContentProcessor(ContentProcessor):
    async def process(self, content: NormalizedContent, keywords: List[str]) -> ProcessedContent:
        await asyncio.sleep(0)

        text = content.content or ""
        cleaned = _WHITESPACE_RE.sub(" ", text).strip()
        lowered = cleaned.lower()

        matched = [kw for kw in keywords if kw and kw.lower() in lowered]
        is_relevant = len(matched) > 0

        result = ProcessedContent(
            is_relevant=is_relevant,
            language="en",
            cleaned_content=cleaned,
            matched_keywords=matched,
            duplicate=False,
        )
        logger.debug(
            "MockContentProcessor: content=%s relevant=%s matched=%s",
            content.source_id,
            is_relevant,
            matched,
        )
        return result
