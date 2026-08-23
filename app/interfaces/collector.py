"""
Collector — common abstraction over Reddit, Telegram, and Web search.

The backend contains NO source-specific business logic. Each concrete
collector (mock or real) only needs to satisfy this interface and return
a list of NormalizedContent.
"""
from abc import ABC, abstractmethod
from typing import List

from app.schemas.content import ContentSource, NormalizedContent


class Collector(ABC):
    """Base interface every content collector must implement."""

    #: Which ContentSource this collector produces. Used for logging /
    #: per-source status tracking (see SourceStatus in schemas/search.py).
    source: ContentSource

    @abstractmethod
    async def search(self, keywords: List[str], search_id: str) -> List[NormalizedContent]:
        """
        Search this source for the given keywords and return normalized
        content.

        Implementations must raise app.core.exceptions.CollectorError on
        failure. A failure in one collector must never take down the
        others — collection_service.py runs all collectors concurrently
        and isolates failures per-collector.
        """
        raise NotImplementedError
