from typing import List

import pytest

from app.core.exceptions import CollectorError
from app.interfaces.collector import Collector
from app.schemas.content import ContentSource, NormalizedContent
from app.services.collection_service import CollectionService


class _FailingCollector(Collector):
    source = ContentSource.TELEGRAM

    async def search(self, keywords: List[str], search_id: str) -> List[NormalizedContent]:
        raise CollectorError("Telegram collection failed")


class _WorkingCollector(Collector):
    source = ContentSource.REDDIT

    async def search(self, keywords: List[str], search_id: str) -> List[NormalizedContent]:
        return [
            NormalizedContent(
                source=ContentSource.REDDIT,
                source_id="r1",
                content="content mentioning " + keywords[0],
                url="https://reddit.com/r1",
            )
        ]


async def test_partial_collector_failure_does_not_lose_successful_results():
    service = CollectionService([_WorkingCollector(), _FailingCollector()])
    result = await service.collect(["weapons"], "search1")

    assert result.source_status["reddit"] == "success"
    assert result.source_status["telegram"] == "failed"
    assert len(result.contents) == 1
    assert result.contents[0].source == ContentSource.REDDIT


async def test_all_collectors_succeed():
    service = CollectionService([_WorkingCollector()])
    result = await service.collect(["weapons"], "search2")
    assert result.source_status["reddit"] == "success"
    assert len(result.contents) == 1
