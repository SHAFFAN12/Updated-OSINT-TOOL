from app.schemas.search import SearchStatus


async def test_create_search_returns_pending_session(search_service):
    session = await search_service.create_search("weapons")
    assert session["status"] == SearchStatus.PENDING.value
    assert session["original_keyword"] == "weapons"
    assert session["_id"]


async def test_run_pipeline_completes_end_to_end(search_service, search_repo, content_repo, analysis_repo):
    session = await search_service.create_search("weapons")
    search_id = session["_id"]

    await search_service.run_pipeline(search_id)

    final = await search_repo.get(search_id)
    assert final["status"] in (SearchStatus.COMPLETED.value, SearchStatus.PARTIAL.value)
    assert final["related_terms"]
    assert final["translations"]
    assert final["statistics"]["collected"] > 0

    all_content = await content_repo.count_by_search(search_id)
    assert all_content == final["statistics"]["collected"]

    relevant_content = await content_repo.count_by_search(search_id, relevant_only=True)
    assert relevant_content == final["statistics"]["relevant"]

    analyses = await analysis_repo.list_by_search(search_id)
    assert len(analyses) == final["statistics"]["analyzed"]


async def test_run_pipeline_unknown_search_id_does_not_raise(search_service):
    # Should log and return quietly rather than crash
    await search_service.run_pipeline("does-not-exist")
