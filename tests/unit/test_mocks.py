import pytest

from app.implementations.mocks.analyzer import MockAIAnalyzer
from app.implementations.mocks.keyword import MockKeywordProvider
from app.implementations.mocks.processor import MockContentProcessor
from app.implementations.mocks.reddit import MockRedditCollector
from app.implementations.mocks.telegram import MockTelegramCollector
from app.implementations.mocks.web import MockWebCollector
from app.schemas.content import ContentSource, NormalizedContent


async def test_mock_keyword_provider_expands_and_translates():
    provider = MockKeywordProvider()
    expansion = await provider.expand_keyword("weapons")
    assert expansion.original_keyword == "weapons"
    assert len(expansion.related_terms) > 0
    assert set(expansion.translations.keys()) == {"urdu", "sindhi", "pashto", "punjabi", "saraiki"}
    for terms in expansion.translations.values():
        assert len(terms) > 0


async def test_mock_reddit_collector_returns_normalized_content():
    collector = MockRedditCollector()
    results = await collector.search(["weapons", "firearms"], "search123")
    assert len(results) > 0
    for item in results:
        assert item.source == ContentSource.REDDIT
        assert item.source_id
        assert item.content
        assert item.url


async def test_mock_telegram_collector_returns_normalized_content():
    collector = MockTelegramCollector()
    results = await collector.search(["weapons"], "search123")
    assert all(r.source == ContentSource.TELEGRAM for r in results)
    assert all(r.title is None for r in results)


async def test_mock_web_collector_returns_normalized_content():
    collector = MockWebCollector()
    results = await collector.search(["weapons"], "search123")
    assert all(r.source == ContentSource.WEB for r in results)
    assert all(r.author is None for r in results)


async def test_mock_processor_flags_relevance_on_keyword_match():
    processor = MockContentProcessor()
    content = NormalizedContent(
        source=ContentSource.WEB,
        source_id="w1",
        content="This article discusses weapons trafficking in detail.",
        url="https://example.com/a",
    )
    processed = await processor.process(content, ["weapons"])
    assert processed.is_relevant is True
    assert "weapons" in processed.matched_keywords


async def test_mock_processor_flags_irrelevant_when_no_match():
    processor = MockContentProcessor()
    content = NormalizedContent(
        source=ContentSource.WEB,
        source_id="w2",
        content="This article is about gardening and flowers.",
        url="https://example.com/b",
    )
    processed = await processor.process(content, ["weapons"])
    assert processed.is_relevant is False
    assert processed.matched_keywords == []


async def test_mock_analyzer_returns_structured_analysis():
    analyzer = MockAIAnalyzer()
    content = NormalizedContent(
        source=ContentSource.REDDIT,
        source_id="r1",
        content="post content",
        url="https://reddit.com/r1",
    )
    from app.schemas.processing import ProcessedContent

    processing = ProcessedContent(
        is_relevant=True, language="en", cleaned_content="post content", matched_keywords=["weapons"]
    )
    analysis = await analyzer.analyze(content, processing)
    assert analysis.threat_level is not None
    assert 0.0 <= analysis.confidence <= 1.0
    assert analysis.model == "mock"


async def test_mock_analyzer_is_deterministic_for_same_content_id():
    analyzer = MockAIAnalyzer()
    content = NormalizedContent(
        source=ContentSource.REDDIT, source_id="stable_id", content="x", url="https://reddit.com/x"
    )
    from app.schemas.processing import ProcessedContent

    processing = ProcessedContent(is_relevant=True, cleaned_content="x", matched_keywords=[])
    a1 = await analyzer.analyze(content, processing)
    a2 = await analyzer.analyze(content, processing)
    assert a1.threat_level == a2.threat_level
    assert a1.confidence == a2.confidence
