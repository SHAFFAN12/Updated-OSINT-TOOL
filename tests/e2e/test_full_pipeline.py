"""
End-to-end test of the complete mock pipeline through the real HTTP API,
matching spec section 25's "most important test":

POST /api/v1/search
    -> Mock Keyword Provider
    -> Mock Reddit / Telegram / Web
    -> Mock Processor
    -> Mock AI Analyzer
    -> MongoDB
    -> GET /api/v1/search/{search_id}/results

This is run against the real FastAPI app (via httpx ASGITransport) with
MongoDB replaced by an in-memory mongomock instance, and background tasks
awaited directly, so it never depends on a running MongoDB server or any
real external API credentials.
"""
import asyncio

import pytest


async def test_health_endpoint(app_client):
    resp = await app_client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["mock_mode"]["keyword_service"] is True


async def test_openapi_and_docs_available(app_client):
    resp = await app_client.get("/openapi.json")
    assert resp.status_code == 200
    resp = await app_client.get("/docs")
    assert resp.status_code == 200
    resp = await app_client.get("/redoc")
    assert resp.status_code == 200


async def test_full_search_pipeline_via_api(app_client, monkeypatch):
    # BackgroundTasks in TestClient/httpx don't run automatically the way
    # they do in a live server, so we drive the pipeline directly through
    # the same dependency-injected SearchService the route uses, then
    # verify everything through the public API.
    from app.dependencies import get_search_service

    create_resp = await app_client.post("/api/v1/search", json={"keyword": "weapons"})
    assert create_resp.status_code == 202
    body = create_resp.json()
    search_id = body["search_id"]
    assert body["keyword"] == "weapons"
    assert body["status"] in ("pending", "keyword_expansion", "collecting", "processing", "analyzing", "completed")

    # Give the FastAPI BackgroundTask a moment to run (httpx ASGITransport
    # does execute background tasks after the response is sent).
    for _ in range(20):
        status_resp = await app_client.get(f"/api/v1/search/{search_id}")
        if status_resp.json()["status"] in ("completed", "partial", "failed"):
            break
        await asyncio.sleep(0.05)

    status_resp = await app_client.get(f"/api/v1/search/{search_id}")
    assert status_resp.status_code == 200
    status_body = status_resp.json()
    assert status_body["status"] in ("completed", "partial")
    assert status_body["statistics"]["collected"] > 0
    assert len(status_body["related_terms"]) > 0
    assert set(status_body["languages"]) == {"urdu", "sindhi", "pashto", "punjabi", "saraiki"}

    results_resp = await app_client.get(f"/api/v1/search/{search_id}/results")
    assert results_resp.status_code == 200
    results_body = results_resp.json()
    assert results_body["page"] == 1
    assert "items" in results_body

    if results_body["items"]:
        item = results_body["items"][0]
        assert item["content"]  # original content preserved
        assert item["url"]
        assert item["threat_level"] in ("LOW", "MEDIUM", "HIGH", "CRITICAL", None)

        # Single-result lookup
        single_resp = await app_client.get(f"/api/v1/results/{item['content_id']}")
        assert single_resp.status_code == 200
        assert single_resp.json()["content_id"] == item["content_id"]

    analytics_resp = await app_client.get("/api/v1/analytics/overview")
    assert analytics_resp.status_code == 200
    analytics_body = analytics_resp.json()
    assert analytics_body["total_searches"] >= 1


async def test_search_status_404_for_unknown_id(app_client):
    resp = await app_client.get("/api/v1/search/does-not-exist")
    assert resp.status_code == 404
    body = resp.json()
    assert body["success"] is False
    assert body["error"]["code"] == "SEARCH_NOT_FOUND"


async def test_result_404_for_unknown_content_id(app_client):
    resp = await app_client.get("/api/v1/results/does-not-exist")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "CONTENT_NOT_FOUND"


async def test_search_validation_error_on_empty_keyword(app_client):
    resp = await app_client.post("/api/v1/search", json={"keyword": ""})
    assert resp.status_code == 422


async def test_pagination_params_respected(app_client):
    create_resp = await app_client.post("/api/v1/search", json={"keyword": "arms"})
    search_id = create_resp.json()["search_id"]

    for _ in range(20):
        status_resp = await app_client.get(f"/api/v1/search/{search_id}")
        if status_resp.json()["status"] in ("completed", "partial", "failed"):
            break
        await asyncio.sleep(0.05)

    resp = await app_client.get(f"/api/v1/search/{search_id}/results?page=1&page_size=2")
    assert resp.status_code == 200
    body = resp.json()
    assert body["page_size"] == 2
    assert len(body["items"]) <= 2
