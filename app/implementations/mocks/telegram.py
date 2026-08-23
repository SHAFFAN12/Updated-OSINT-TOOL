"""Mock TelegramCollector — generates deterministic fake Telegram messages."""
import asyncio
import uuid
from datetime import datetime, timezone
from typing import List

from app.core.logging import get_logger
from app.interfaces.collector import Collector
from app.schemas.content import ContentSource, NormalizedContent

logger = get_logger(__name__)


class MockTelegramCollector(Collector):
    source = ContentSource.TELEGRAM

    async def search(self, keywords: List[str], search_id: str) -> List[NormalizedContent]:
        await asyncio.sleep(0)
        results: List[NormalizedContent] = []
        for i, kw in enumerate(keywords[:5]):
            source_id = f"telegram_{uuid.uuid4().hex[:8]}"
            results.append(
                NormalizedContent(
                    source=ContentSource.TELEGRAM,
                    source_id=source_id,
                    author=f"mock_channel_{i}",
                    title=None,
                    content=(
                        f"Mock Telegram message mentioning '{kw}', generated for "
                        f"search {search_id}."
                    ),
                    url=f"https://t.me/mock_channel_{i}/{source_id}",
                    published_at=datetime.now(timezone.utc),
                )
            )
        logger.info("MockTelegramCollector returned %d items for search %s", len(results), search_id)
        return results
