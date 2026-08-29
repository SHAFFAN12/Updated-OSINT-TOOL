"""
Unit tests for the real WebCollector adapter.

All tests use pytest-mock to patch httpx.AsyncClient so they run with
zero external dependencies (no real network calls, no API keys).
"""
from __future__ import annotations

import json
from typing import Any, Dict
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.exceptions import CollectorError
from app.implementations.adapters.web import (
    WebCollector,
    _extract_domain,
    _parse_date,
    _stable_source_id,
)
from app.schemas.content import ContentSource


# ---------------------------------------------------------------------------
# Helper factories
# ---------------------------------------------------------------------------

def _make_response(
    status_code: int = 200,
    body: Any = None,
    raise_exc: Exception | None = None,
) -> MagicMock:
    """Build a mock httpx response object.
    
    httpx's Response.json() is a regular synchronous method — use MagicMock,
    not AsyncMock, so the adapter's ``data = response.json()`` call works.
    """
    mock = MagicMock()
    mock.status_code = status_code
    if raise_exc:
        # client.get / client.post should raise this, not the response
        mock.side_effect = raise_exc
    else:
        mock.json.return_value = body or {}
    return mock


def _ddg_body(n_topics: int = 3) -> Dict:
    """Minimal DuckDuckGo Instant Answer API JSON body."""
    return {
        "AbstractURL": "https://en.wikipedia.org/wiki/Weapon",
        "AbstractText": "A weapon is a tool used to harm people.",
        "Heading": "Weapon",
        "RelatedTopics": [
            {
                "FirstURL": f"https://duckduckgo.com/?q=topic{i}",
                "Text": f"Topic {i} about weapons",
            }
            for i in range(n_topics)
        ],
    }


def _serper_body(n: int = 3) -> Dict:
    """Minimal Serper JSON body."""
    return {
        "organic": [
            {
                "link": f"https://news.example.com/article-{i}",
                "title": f"Weapons news article {i}",
                "snippet": f"Detailed snippet about weapons #{i}.",
                "date": "2026-08-01",
            }
            for i in range(n)
        ]
    }


def _tavily_body(n: int = 3) -> Dict:
    return {
        "results": [
            {
                "url": f"https://blog.example.org/post-{i}",
                "title": f"Tavily result {i}",
                "content": f"Article body referencing weapons, item {i}.",
                "published_date": "2026-08-10T09:00:00Z",
            }
            for i in range(n)
        ]
    }


def _google_body(n: int = 3) -> Dict:
    return {
        "items": [
            {
                "link": f"https://globalpost.com/article-{i}",
                "title": f"Google result {i}",
                "snippet": f"Google snippet for weapons item {i}.",
                "pagemap": {},
            }
            for i in range(n)
        ]
    }


# ---------------------------------------------------------------------------
# Utility helper tests
# ---------------------------------------------------------------------------

def test_stable_source_id_is_deterministic():
    a = _stable_source_id("https://example.com/article")
    b = _stable_source_id("https://example.com/article")
    assert a == b
    assert a.startswith("web_")


def test_stable_source_id_differs_for_different_urls():
    assert _stable_source_id("https://a.com/1") != _stable_source_id("https://b.com/2")


def test_extract_domain_strips_www():
    assert _extract_domain("https://www.bbc.com/news") == "bbc.com"


def test_extract_domain_returns_none_for_invalid_url():
    assert _extract_domain("not-a-url") is None


def test_parse_date_iso_utc():
    dt = _parse_date("2026-08-01T12:00:00Z")
    assert dt is not None
    assert dt.year == 2026


def test_parse_date_date_only():
    dt = _parse_date("2026-08-01")
    assert dt is not None
    assert dt.month == 8


def test_parse_date_none():
    assert _parse_date(None) is None


def test_parse_date_garbage():
    assert _parse_date("not-a-date") is None


# ---------------------------------------------------------------------------
# Constructor validation
# ---------------------------------------------------------------------------

def test_constructor_rejects_unknown_provider():
    with pytest.raises(CollectorError, match="Unknown WEB_SEARCH_PROVIDER"):
        WebCollector(provider="bing", api_key="key")


def test_constructor_requires_api_key_for_serper():
    with pytest.raises(CollectorError, match="WEB_SEARCH_API_KEY"):
        WebCollector(provider="serper", api_key="")


def test_constructor_requires_api_key_for_tavily():
    with pytest.raises(CollectorError, match="WEB_SEARCH_API_KEY"):
        WebCollector(provider="tavily", api_key="")


def test_constructor_requires_google_cx_for_google():
    with pytest.raises(CollectorError, match="CX"):
        WebCollector(provider="google", api_key="key", google_cx="")


def test_constructor_duckduckgo_needs_no_key():
    # Should not raise even with an empty api_key
    collector = WebCollector(provider="duckduckgo", api_key="")
    assert collector.provider == "duckduckgo"


# ---------------------------------------------------------------------------
# DuckDuckGo provider
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_duckduckgo_returns_normalized_content():
    collector = WebCollector(provider="duckduckgo", api_key="")
    mock_resp = _make_response(body=_ddg_body(3))

    with patch("app.implementations.adapters.web.httpx.AsyncClient") as mock_client_cls:
        ctx = AsyncMock()
        ctx.__aenter__ = AsyncMock(return_value=ctx)
        ctx.__aexit__ = AsyncMock(return_value=False)
        ctx.get = AsyncMock(return_value=mock_resp)
        ctx.post = AsyncMock(return_value=mock_resp)
        mock_client_cls.return_value = ctx

        results = await collector.search(["weapons"], "s1")

    assert len(results) > 0
    for r in results:
        assert r.source == ContentSource.WEB
        assert r.source_id.startswith("web_")
        assert r.content
        assert r.url.startswith("http")


@pytest.mark.asyncio
async def test_duckduckgo_returns_empty_list_for_no_results():
    collector = WebCollector(provider="duckduckgo", api_key="")
    empty_body = {"AbstractURL": "", "AbstractText": "", "Heading": "", "RelatedTopics": []}
    mock_resp = _make_response(body=empty_body)

    with patch("app.implementations.adapters.web.httpx.AsyncClient") as mock_client_cls:
        ctx = AsyncMock()
        ctx.__aenter__ = AsyncMock(return_value=ctx)
        ctx.__aexit__ = AsyncMock(return_value=False)
        ctx.get = AsyncMock(return_value=mock_resp)
        ctx.post = AsyncMock(return_value=mock_resp)
        mock_client_cls.return_value = ctx

        results = await collector.search(["weapons"], "s2")

    assert results == []


@pytest.mark.asyncio
async def test_duckduckgo_http_error_raises_collector_error():
    import httpx as _httpx

    collector = WebCollector(provider="duckduckgo", api_key="")

    with patch("app.implementations.adapters.web.httpx.AsyncClient") as mock_client_cls:
        ctx = AsyncMock()
        ctx.__aenter__ = AsyncMock(return_value=ctx)
        ctx.__aexit__ = AsyncMock(return_value=False)
        ctx.get = AsyncMock(side_effect=_httpx.HTTPError("connection refused"))
        mock_client_cls.return_value = ctx

        with pytest.raises(CollectorError):
            await collector.search(["weapons"], "s3")


@pytest.mark.asyncio
async def test_duckduckgo_non_200_raises_collector_error():
    collector = WebCollector(provider="duckduckgo", api_key="")
    mock_resp = _make_response(status_code=503)

    with patch("app.implementations.adapters.web.httpx.AsyncClient") as mock_client_cls:
        ctx = AsyncMock()
        ctx.__aenter__ = AsyncMock(return_value=ctx)
        ctx.__aexit__ = AsyncMock(return_value=False)
        ctx.get = AsyncMock(return_value=mock_resp)
        mock_client_cls.return_value = ctx

        with pytest.raises(CollectorError):
            await collector.search(["weapons"], "s4")


# ---------------------------------------------------------------------------
# Serper provider
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_serper_returns_normalized_content():
    collector = WebCollector(provider="serper", api_key="fake_key")
    mock_resp = _make_response(body=_serper_body(3))

    with patch("app.implementations.adapters.web.httpx.AsyncClient") as mock_client_cls:
        ctx = AsyncMock()
        ctx.__aenter__ = AsyncMock(return_value=ctx)
        ctx.__aexit__ = AsyncMock(return_value=False)
        ctx.post = AsyncMock(return_value=mock_resp)
        mock_client_cls.return_value = ctx

        results = await collector.search(["weapons"], "s5")

    assert len(results) == 3
    assert all(r.source == ContentSource.WEB for r in results)
    # published_at should be parsed from "2026-08-01"
    assert all(r.published_at is not None for r in results)


@pytest.mark.asyncio
async def test_serper_rate_limit_raises_collector_error():
    collector = WebCollector(provider="serper", api_key="fake_key")
    mock_resp = _make_response(status_code=429)

    with patch("app.implementations.adapters.web.httpx.AsyncClient") as mock_client_cls:
        ctx = AsyncMock()
        ctx.__aenter__ = AsyncMock(return_value=ctx)
        ctx.__aexit__ = AsyncMock(return_value=False)
        ctx.post = AsyncMock(return_value=mock_resp)
        mock_client_cls.return_value = ctx

        with pytest.raises(CollectorError, match="rate limit"):
            await collector.search(["weapons"], "s6")


# ---------------------------------------------------------------------------
# Tavily provider
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_tavily_returns_normalized_content():
    collector = WebCollector(provider="tavily", api_key="fake_key")
    mock_resp = _make_response(body=_tavily_body(3))

    with patch("app.implementations.adapters.web.httpx.AsyncClient") as mock_client_cls:
        ctx = AsyncMock()
        ctx.__aenter__ = AsyncMock(return_value=ctx)
        ctx.__aexit__ = AsyncMock(return_value=False)
        ctx.post = AsyncMock(return_value=mock_resp)
        mock_client_cls.return_value = ctx

        results = await collector.search(["weapons"], "s7")

    assert len(results) == 3
    assert all(r.source == ContentSource.WEB for r in results)
    assert all(r.published_at is not None for r in results)


# ---------------------------------------------------------------------------
# Google provider
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_google_returns_normalized_content():
    collector = WebCollector(provider="google", api_key="fake_key", google_cx="fake_cx")
    mock_resp = _make_response(body=_google_body(3))

    with patch("app.implementations.adapters.web.httpx.AsyncClient") as mock_client_cls:
        ctx = AsyncMock()
        ctx.__aenter__ = AsyncMock(return_value=ctx)
        ctx.__aexit__ = AsyncMock(return_value=False)
        ctx.get = AsyncMock(return_value=mock_resp)
        mock_client_cls.return_value = ctx

        results = await collector.search(["weapons"], "s8")

    assert len(results) == 3
    for r in results:
        assert r.source == ContentSource.WEB
        assert r.title
        assert r.content


# ---------------------------------------------------------------------------
# General / cross-provider behaviour
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_empty_keywords_returns_empty_list():
    collector = WebCollector(provider="duckduckgo", api_key="")
    results = await collector.search([], "s9")
    assert results == []


@pytest.mark.asyncio
async def test_only_first_5_keywords_are_used():
    """Collector caps at 5 keywords regardless of how many are supplied."""
    collector = WebCollector(provider="duckduckgo", api_key="")
    call_count = 0

    async def fake_fetch(client, keyword):
        nonlocal call_count
        call_count += 1
        return []

    collector._fetch = fake_fetch  # type: ignore[assignment]

    with patch("app.implementations.adapters.web.httpx.AsyncClient") as mock_client_cls:
        ctx = AsyncMock()
        ctx.__aenter__ = AsyncMock(return_value=ctx)
        ctx.__aexit__ = AsyncMock(return_value=False)
        mock_client_cls.return_value = ctx

        await collector.search(
            ["kw1", "kw2", "kw3", "kw4", "kw5", "kw6", "kw7"], "s10"
        )

    assert call_count == 5


@pytest.mark.asyncio
async def test_duplicate_urls_are_deduplicated():
    collector = WebCollector(provider="duckduckgo", api_key="")

    # Produce two keywords, both of which "return" the same URL
    dup_url = "https://example.com/dup-article"
    ddg_dup = {
        "AbstractURL": dup_url,
        "AbstractText": "Some content about weapons.",
        "Heading": "Weapons",
        "RelatedTopics": [],
    }
    mock_resp = _make_response(body=ddg_dup)

    with patch("app.implementations.adapters.web.httpx.AsyncClient") as mock_client_cls:
        ctx = AsyncMock()
        ctx.__aenter__ = AsyncMock(return_value=ctx)
        ctx.__aexit__ = AsyncMock(return_value=False)
        ctx.get = AsyncMock(return_value=mock_resp)
        ctx.post = AsyncMock(return_value=mock_resp)
        mock_client_cls.return_value = ctx

        results = await collector.search(["weapons", "firearms"], "s11")

    urls = [r.url for r in results]
    assert len(urls) == len(set(urls)), "Duplicate URLs were not deduplicated"


@pytest.mark.asyncio
async def test_normalized_content_schema_compliance():
    """All returned items must comply with the NormalizedContent contract."""
    collector = WebCollector(provider="serper", api_key="fake_key")
    mock_resp = _make_response(body=_serper_body(5))

    with patch("app.implementations.adapters.web.httpx.AsyncClient") as mock_client_cls:
        ctx = AsyncMock()
        ctx.__aenter__ = AsyncMock(return_value=ctx)
        ctx.__aexit__ = AsyncMock(return_value=False)
        ctx.post = AsyncMock(return_value=mock_resp)
        mock_client_cls.return_value = ctx

        results = await collector.search(["weapons"], "s12")

    for r in results:
        assert r.source == ContentSource.WEB
        assert r.source_id.startswith("web_")
        assert r.url.startswith("http")
        assert r.content  # content must be non-empty
        # optional fields may be None — we just assert they exist on the model
        _ = r.author
        _ = r.title
        _ = r.published_at
