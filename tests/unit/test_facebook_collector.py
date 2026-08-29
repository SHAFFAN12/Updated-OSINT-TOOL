"""
Unit tests for FacebookCollector and MockFacebookCollector.
"""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.implementations.adapters.facebook import FacebookCollector, _stable_fb_id
from app.implementations.mocks.facebook import MockFacebookCollector
from app.schemas.content import ContentSource


def _make_mock_response(status_code: int = 200, json_data: dict = None, html_text: str = None):
    mock = MagicMock()
    mock.status_code = status_code
    mock.json.return_value = json_data or {}
    mock.text = html_text if html_text is not None else """
    <html><body>
        <li class="b_algo">
            <h2>Facebook: Cybersecurity Alerts</h2>
            <p>Public page sharing daily security alerts and threat feeds.</p>
            <a href="https://www.facebook.com/cybersecurity_alerts">Link</a>
        </li>
    </body></html>
    """
    return mock


def test_stable_fb_id_deterministic():
    id1 = _stable_fb_id("https://facebook.com/page1/post123")
    id2 = _stable_fb_id("https://facebook.com/page1/post123")
    assert id1 == id2
    assert id1.startswith("fb_")


@pytest.mark.asyncio
async def test_mock_facebook_collector():
    collector = MockFacebookCollector()
    results = await collector.search(["ransomware"], "search_1")
    assert len(results) > 0
    for r in results:
        assert r.source == ContentSource.FACEBOOK
        assert r.source_id.startswith("fb_")
        assert "ransomware" in r.content or "ransomware" in r.title


@pytest.mark.asyncio
async def test_real_facebook_collector_public_search():
    collector = FacebookCollector()
    mock_resp = _make_mock_response(200)

    with patch("app.implementations.adapters.facebook.httpx.AsyncClient") as mock_client_cls:
        ctx = AsyncMock()
        ctx.__aenter__ = AsyncMock(return_value=ctx)
        ctx.__aexit__ = AsyncMock(return_value=False)
        ctx.get = AsyncMock(return_value=mock_resp)
        mock_client_cls.return_value = ctx

        results = await collector.search(["threats"], "search_2")

    assert len(results) > 0
    for item in results:
        assert item.source == ContentSource.FACEBOOK
        assert item.source_id.startswith("fb_")
        assert item.content


@pytest.mark.asyncio
async def test_real_facebook_collector_graph_api():
    collector = FacebookCollector(access_token="fake_token_123")
    mock_graph = {
        "data": [
            {
                "id": "100200300",
                "name": "Security Intelligence Page",
                "about": "Official threat monitoring page.",
                "link": "https://www.facebook.com/100200300",
            }
        ]
    }
    mock_resp = _make_mock_response(200, json_data=mock_graph)

    with patch("app.implementations.adapters.facebook.httpx.AsyncClient") as mock_client_cls:
        ctx = AsyncMock()
        ctx.__aenter__ = AsyncMock(return_value=ctx)
        ctx.__aexit__ = AsyncMock(return_value=False)
        ctx.get = AsyncMock(return_value=mock_resp)
        mock_client_cls.return_value = ctx

        results = await collector.search(["malware"], "search_3")

    assert len(results) == 1
    assert results[0].source == ContentSource.FACEBOOK
    assert results[0].author == "Security Intelligence Page"
    assert "https://www.facebook.com/100200300" == results[0].url
