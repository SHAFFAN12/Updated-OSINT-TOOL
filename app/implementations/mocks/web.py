"""Mock WebCollector — generates deterministic fake web search results."""
import asyncio
import uuid
from datetime import datetime, timezone
from typing import List

from app.core.logging import get_logger
from app.interfaces.collector import Collector
from app.schemas.content import ContentSource, NormalizedContent

logger = get_logger(__name__)


class MockWebCollector(Collector):
    source = ContentSource.WEB

    async def search(self, keywords: List[str], search_id: str) -> List[NormalizedContent]:
        await asyncio.sleep(0)
        results: List[NormalizedContent] = []
        for i, kw in enumerate(keywords[:5]):
            source_id = f"web_{uuid.uuid4().hex[:8]}"
            results.append(
                NormalizedContent(
                    source=ContentSource.WEB,
                    source_id=source_id,
                    author=None,
                    title=f"Article referencing {kw}",
                    content=(
                        f"Mock web article body referencing '{kw}'. Generated for "
                        f"search {search_id}."
                    ),
                    url=f"https://example.com/articles/{source_id}",
                    published_at=datetime.now(timezone.utc),
                )
            )
        logger.info("MockWebCollector returned %d items for search %s", len(results), search_id)
        return results
