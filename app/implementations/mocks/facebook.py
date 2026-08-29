"""Mock FacebookCollector — generates deterministic fake Facebook public post results."""
import asyncio
import uuid
from datetime import datetime, timezone
from typing import List

from app.core.logging import get_logger
from app.interfaces.collector import Collector
from app.schemas.content import ContentSource, NormalizedContent

logger = get_logger(__name__)


class MockFacebookCollector(Collector):
    source = ContentSource.FACEBOOK

    async def search(self, keywords: List[str], search_id: str) -> List[NormalizedContent]:
        await asyncio.sleep(0)
        results: List[NormalizedContent] = []
        for i, kw in enumerate(keywords[:5]):
            source_id = f"fb_{uuid.uuid4().hex[:8]}"
            results.append(
                NormalizedContent(
                    source=ContentSource.FACEBOOK,
                    source_id=source_id,
                    author=f"PublicPage_{i+1}",
                    title=f"Facebook public post regarding {kw}",
                    content=(
                        f"Public discussion and alerts on Facebook mentioning '{kw}'. "
                        f"Collected for search {search_id}."
                    ),
                    url=f"https://www.facebook.com/groups/security_intel/posts/{source_id}",
                    published_at=datetime.now(timezone.utc),
                )
            )
        logger.info("MockFacebookCollector returned %d items for search %s", len(results), search_id)
        return results
