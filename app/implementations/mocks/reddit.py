"""Mock RedditCollector — generates deterministic fake Reddit posts."""
import asyncio
import uuid
from datetime import datetime, timezone
from typing import List

from app.core.logging import get_logger
from app.interfaces.collector import Collector
from app.schemas.content import ContentSource, NormalizedContent

logger = get_logger(__name__)


class MockRedditCollector(Collector):
    source = ContentSource.REDDIT

    async def search(self, keywords: List[str], search_id: str) -> List[NormalizedContent]:
        await asyncio.sleep(0)
        results: List[NormalizedContent] = []
        for i, kw in enumerate(keywords[:5]):
            source_id = f"reddit_{uuid.uuid4().hex[:8]}"
            results.append(
                NormalizedContent(
                    source=ContentSource.REDDIT,
                    source_id=source_id,
                    author=f"mock_user_{i}",
                    title=f"Discussion about {kw}",
                    content=(
                        f"This is a mock Reddit post discussing '{kw}'. "
                        f"Generated for search {search_id} to exercise the pipeline."
                    ),
                    url=f"https://reddit.com/r/mock/comments/{source_id}",
                    published_at=datetime.now(timezone.utc),
                )
            )
        logger.info("MockRedditCollector returned %d items for search %s", len(results), search_id)
        return results
