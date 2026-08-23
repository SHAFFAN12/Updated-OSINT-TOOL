from app.schemas.analysis import ThreatAnalysis, ThreatLevel
from app.schemas.content import ContentSource, NormalizedContent
from app.schemas.processing import ProcessedContent
from app.schemas.search import SearchStatus


async def test_search_repository_create_and_get(search_repo):
    doc = await search_repo.create("weapons", ["sindhi", "pashto"])
    fetched = await search_repo.get(doc["_id"])
    assert fetched is not None
    assert fetched["original_keyword"] == "weapons"
    assert fetched["status"] == SearchStatus.PENDING.value


async def test_search_repository_update_status_sets_completed_at(search_repo):
    doc = await search_repo.create("weapons", [])
    await search_repo.update_status(doc["_id"], SearchStatus.COMPLETED)
    fetched = await search_repo.get(doc["_id"])
    assert fetched["status"] == SearchStatus.COMPLETED.value
    assert fetched["completed_at"] is not None


async def test_search_repository_update_statistics(search_repo):
    doc = await search_repo.create("weapons", [])
    await search_repo.update_statistics(doc["_id"], collected=10, relevant=5, analyzed=5)
    fetched = await search_repo.get(doc["_id"])
    assert fetched["statistics"]["collected"] == 10
    assert fetched["statistics"]["relevant"] == 5
    assert fetched["statistics"]["analyzed"] == 5


async def test_content_repository_insert_and_get(content_repo):
    content = NormalizedContent(
        source=ContentSource.WEB, source_id="w1", content="hello", url="https://example.com/1"
    )
    content_id = await content_repo.insert("search1", content)
    fetched = await content_repo.get(content_id)
    assert fetched["content"] == "hello"
    assert fetched["processing"] is None


async def test_content_repository_update_processing_preserves_original(content_repo):
    content = NormalizedContent(
        source=ContentSource.WEB, source_id="w2", content="original text", url="https://example.com/2"
    )
    content_id = await content_repo.insert("search1", content)
    processed = ProcessedContent(is_relevant=True, language="en", cleaned_content="cleaned text", matched_keywords=["x"])
    await content_repo.update_processing(content_id, processed)

    fetched = await content_repo.get(content_id)
    # Original content must NOT be overwritten
    assert fetched["content"] == "original text"
    assert fetched["processing"]["cleaned_content"] == "cleaned text"


async def test_content_repository_list_by_search_relevant_only(content_repo):
    c1 = NormalizedContent(source=ContentSource.WEB, source_id="a", content="a", url="https://x.com/a")
    c2 = NormalizedContent(source=ContentSource.WEB, source_id="b", content="b", url="https://x.com/b")
    id1 = await content_repo.insert("search1", c1)
    id2 = await content_repo.insert("search1", c2)

    await content_repo.update_processing(id1, ProcessedContent(is_relevant=True, cleaned_content="a", matched_keywords=["x"]))
    await content_repo.update_processing(id2, ProcessedContent(is_relevant=False, cleaned_content="b"))

    relevant = await content_repo.list_by_search("search1", relevant_only=True)
    assert len(relevant) == 1
    assert relevant[0]["_id"] == id1


async def test_analysis_repository_insert_and_get(content_repo, analysis_repo):
    content = NormalizedContent(source=ContentSource.REDDIT, source_id="r1", content="x", url="https://reddit.com/r1")
    content_id = await content_repo.insert("search1", content)

    analysis = ThreatAnalysis(
        threat_level=ThreatLevel.HIGH,
        confidence=0.9,
        summary="s",
        meaning="m",
        reason="r",
        indicators=["i1"],
        recommendation="rec",
        model="mock",
    )
    await analysis_repo.insert("search1", content_id, analysis)

    fetched = await analysis_repo.get_by_content(content_id)
    assert fetched["threat_level"] == "HIGH"
    assert fetched["confidence"] == 0.9
