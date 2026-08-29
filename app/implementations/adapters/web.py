"""
Real WebCollector adapter — searches public web sources and normalises results.

Supported providers (set WEB_SEARCH_PROVIDER / WEB_SEARCH_API_KEY in .env):
  duckduckgo  — DDG Instant-Answer HTML search endpoint (no key required)
  serper      — serper.dev JSON search API  (WEB_SEARCH_API_KEY required)
  tavily      — tavily.com search API       (WEB_SEARCH_API_KEY required)
  google      — Google Custom Search JSON API (WEB_SEARCH_API_KEY required,
                also needs GOOGLE_CX via web_search_cx setting)

The public interface is identical regardless of provider:
    async def search(keywords, search_id) -> List[NormalizedContent]

Every result is normalised into the common NormalizedContent contract:
    source       = ContentSource.WEB
    source_id    = "web_<sha256_of_url>"   (stable, URL-derived)
    author       = domain extracted from URL (e.g. "bbc.com") or None
    title        = article / page title
    content      = snippet / body text (may be truncated by provider)
    url          = canonical result URL
    published_at = UTC datetime if the provider supplies a date, else None
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Dict, List, Optional
from urllib.parse import urlparse

import httpx

from app.core.config import get_settings
from app.core.exceptions import CollectorError
from app.core.logging import get_logger
from app.interfaces.collector import Collector
from app.schemas.content import ContentSource, NormalizedContent

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_SUPPORTED_PROVIDERS = {"duckduckgo", "serper", "tavily", "google"}
_MAX_KEYWORDS = 5          # mirrors the mock collector limit
_MAX_RESULTS_PER_KW = 10   # results fetched per keyword per provider call
_TIMEOUT = httpx.Timeout(20.0, connect=10.0)


def _stable_source_id(url: str) -> str:
    """Return a short, stable, URL-derived source_id (no UUID randomness)."""
    digest = hashlib.sha256(url.encode()).hexdigest()[:16]
    return f"web_{digest}"


def _extract_domain(url: str) -> Optional[str]:
    """Return the registrable hostname from a URL, or None."""
    try:
        host = urlparse(url).hostname or ""
        # Strip leading 'www.'
        return re.sub(r"^www\.", "", host) or None
    except Exception:
        return None


def _parse_date(value: Optional[str]) -> Optional[datetime]:
    """Try to parse a date string into a UTC-aware datetime."""
    if not value:
        return None
    formats = [
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d",
        "%a, %d %b %Y %H:%M:%S %z",
        "%a, %d %b %Y %H:%M:%S GMT",
    ]
    for fmt in formats:
        try:
            dt = datetime.strptime(value, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            continue
    return None


def _build_normalized(
    *,
    url: str,
    title: Optional[str],
    snippet: Optional[str],
    published_raw: Optional[str] = None,
    author: Optional[str] = None,
) -> Optional[NormalizedContent]:
    """
    Build a NormalizedContent object from raw provider fields.
    Returns None if the URL or content is unusable.
    """
    url = (url or "").strip()
    if not url or not url.startswith("http"):
        return None

    content = (snippet or "").strip() or (title or "").strip()
    if not content:
        return None

    return NormalizedContent(
        source=ContentSource.WEB,
        source_id=_stable_source_id(url),
        author=author or _extract_domain(url),
        title=(title or "").strip() or None,
        content=content,
        url=url,
        published_at=_parse_date(published_raw),
    )


# ---------------------------------------------------------------------------
# Provider-specific fetch functions
# ---------------------------------------------------------------------------

async def _search_duckduckgo(
    client: httpx.AsyncClient,
    keyword: str,
) -> List[Dict]:
    """
    Use the DuckDuckGo HTML endpoint (no API key required).

    DDG does not offer an official JSON search API so we use the
    Instant Answer API which returns structured results for some queries
    and falls back to a related-topics list.  Results are intentionally
    limited — this is the zero-credential fallback only.
    """
    try:
        response = await client.get(
            "https://api.duckduckgo.com/",
            params={
                "q": keyword,
                "format": "json",
                "no_html": "1",
                "skip_disambig": "1",
                "no_redirect": "1",
            },
            headers={
                "Accept": "application/json",
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
                ),
            },
        )
    except httpx.HTTPError as exc:
        raise CollectorError("DuckDuckGo request failed.") from exc

    if response.status_code != 200:
        raise CollectorError(
            f"DuckDuckGo returned status {response.status_code}."
        )

    try:
        data = response.json()
    except ValueError as exc:
        raise CollectorError("DuckDuckGo returned invalid JSON.") from exc

    raw_items: List[Dict] = []

    # Instant-answer abstract
    if data.get("AbstractURL") and data.get("AbstractText"):
        raw_items.append(
            {
                "url": data["AbstractURL"],
                "title": data.get("Heading") or keyword,
                "snippet": data["AbstractText"],
                "date": None,
            }
        )

    # Related topics
    for topic in data.get("RelatedTopics", [])[:_MAX_RESULTS_PER_KW]:
        # Topics can have nested sub-topics
        if "Topics" in topic:
            for sub in topic["Topics"]:
                url = sub.get("FirstURL") or ""
                text = sub.get("Text") or ""
                if url and text:
                    raw_items.append(
                        {"url": url, "title": text[:120], "snippet": text, "date": None}
                    )
        else:
            url = topic.get("FirstURL") or ""
            text = topic.get("Text") or ""
            if url and text:
                raw_items.append(
                    {"url": url, "title": text[:120], "snippet": text, "date": None}
                )

    return raw_items[:_MAX_RESULTS_PER_KW]


async def _search_serper(
    client: httpx.AsyncClient,
    keyword: str,
    api_key: str,
) -> List[Dict]:
    """Search via serper.dev (requires WEB_SEARCH_API_KEY)."""
    try:
        response = await client.post(
            "https://google.serper.dev/search",
            json={"q": keyword, "num": _MAX_RESULTS_PER_KW},
            headers={
                "X-API-KEY": api_key,
                "Content-Type": "application/json",
            },
        )
    except httpx.HTTPError as exc:
        raise CollectorError("Serper request failed.") from exc

    if response.status_code == 429:
        raise CollectorError("Serper rate limit reached.")
    if response.status_code != 200:
        raise CollectorError(f"Serper returned status {response.status_code}.")

    try:
        data = response.json()
    except ValueError as exc:
        raise CollectorError("Serper returned invalid JSON.") from exc

    raw_items = []
    for item in data.get("organic", []):
        raw_items.append(
            {
                "url": item.get("link", ""),
                "title": item.get("title", ""),
                "snippet": item.get("snippet", ""),
                "date": item.get("date"),
            }
        )
    return raw_items


async def _search_tavily(
    client: httpx.AsyncClient,
    keyword: str,
    api_key: str,
) -> List[Dict]:
    """Search via tavily.com (requires WEB_SEARCH_API_KEY)."""
    try:
        response = await client.post(
            "https://api.tavily.com/search",
            json={
                "api_key": api_key,
                "query": keyword,
                "search_depth": "basic",
                "max_results": _MAX_RESULTS_PER_KW,
                "include_answer": False,
                "include_raw_content": False,
            },
            headers={"Content-Type": "application/json"},
        )
    except httpx.HTTPError as exc:
        raise CollectorError("Tavily request failed.") from exc

    if response.status_code == 429:
        raise CollectorError("Tavily rate limit reached.")
    if response.status_code != 200:
        raise CollectorError(f"Tavily returned status {response.status_code}.")

    try:
        data = response.json()
    except ValueError as exc:
        raise CollectorError("Tavily returned invalid JSON.") from exc

    raw_items = []
    for item in data.get("results", []):
        raw_items.append(
            {
                "url": item.get("url", ""),
                "title": item.get("title", ""),
                "snippet": item.get("content", ""),
                "date": item.get("published_date"),
            }
        )
    return raw_items


async def _search_google(
    client: httpx.AsyncClient,
    keyword: str,
    api_key: str,
    cx: str,
) -> List[Dict]:
    """
    Search via Google Custom Search JSON API
    (requires WEB_SEARCH_API_KEY and a Programmable Search Engine CX id).
    """
    try:
        response = await client.get(
            "https://www.googleapis.com/customsearch/v1",
            params={
                "key": api_key,
                "cx": cx,
                "q": keyword,
                "num": min(_MAX_RESULTS_PER_KW, 10),  # API max is 10
            },
        )
    except httpx.HTTPError as exc:
        raise CollectorError("Google Custom Search request failed.") from exc

    if response.status_code == 429:
        raise CollectorError("Google Custom Search quota exceeded.")
    if response.status_code != 200:
        raise CollectorError(
            f"Google Custom Search returned status {response.status_code}."
        )

    try:
        data = response.json()
    except ValueError as exc:
        raise CollectorError("Google Custom Search returned invalid JSON.") from exc

    raw_items = []
    for item in data.get("items", []):
        snippet = item.get("snippet", "")
        # Page-map can carry a publication date
        date_raw = None
        page_map = item.get("pagemap", {})
        metatags = page_map.get("metatags", [{}])
        if metatags:
            date_raw = metatags[0].get("article:published_time") or metatags[0].get(
                "og:article:published_time"
            )
        raw_items.append(
            {
                "url": item.get("link", ""),
                "title": item.get("title", ""),
                "snippet": snippet,
                "date": date_raw,
            }
        )
    return raw_items


# ---------------------------------------------------------------------------
# Public WebCollector
# ---------------------------------------------------------------------------

class WebCollector(Collector):
    """
    Real web search collector.

    Fetches public web search results for each keyword in the expanded set
    and normalises them into NormalizedContent objects.

    Configuration (via Settings / .env):
        WEB_SEARCH_PROVIDER  — which backend to use (default: duckduckgo)
        WEB_SEARCH_API_KEY   — API key (required for serper / tavily / google)

    Raises CollectorError on any unrecoverable network or API error.
    """

    source = ContentSource.WEB

    def __init__(
        self,
        provider: Optional[str] = None,
        api_key: Optional[str] = None,
        google_cx: Optional[str] = None,
    ) -> None:
        settings = get_settings()
        self.provider = (provider or settings.web_search_provider).strip().lower()
        self.api_key = api_key or settings.web_search_api_key
        self.google_cx = google_cx or getattr(settings, "web_search_google_cx", "")

        if self.provider not in _SUPPORTED_PROVIDERS:
            raise CollectorError(
                f"Unknown WEB_SEARCH_PROVIDER '{self.provider}'. "
                f"Supported: {sorted(_SUPPORTED_PROVIDERS)}"
            )
        if self.provider != "duckduckgo" and not self.api_key:
            raise CollectorError(
                f"Provider '{self.provider}' requires WEB_SEARCH_API_KEY to be set."
            )
        if self.provider == "google" and not self.google_cx:
            raise CollectorError(
                "Google Custom Search requires a Programmable Search Engine CX id "
                "(set WEB_SEARCH_GOOGLE_CX in .env)."
            )

    async def search(self, keywords: List[str], search_id: str) -> List[NormalizedContent]:
        """
        Search the configured web provider for each keyword and return
        deduplicated, normalised results.
        """
        if not keywords:
            return []

        search_keywords = [
            kw.strip() for kw in keywords[:_MAX_KEYWORDS] if kw and kw.strip()
        ]
        if not search_keywords:
            return []

        results: List[NormalizedContent] = []
        seen_urls: set[str] = set()

        try:
            async with httpx.AsyncClient(
                timeout=_TIMEOUT, follow_redirects=True
            ) as client:
                for keyword in search_keywords:
                    raw_items = await self._fetch(client, keyword)
                    for item in raw_items:
                        url = (item.get("url") or "").strip()
                        if not url or url in seen_urls:
                            continue
                        seen_urls.add(url)
                        normalized = _build_normalized(
                            url=url,
                            title=item.get("title"),
                            snippet=item.get("snippet"),
                            published_raw=item.get("date"),
                        )
                        if normalized:
                            results.append(normalized)

        except CollectorError:
            raise
        except Exception as exc:
            logger.exception(
                "Unexpected WebCollector error for search %s", search_id
            )
            raise CollectorError("Web collection failed unexpectedly.") from exc

        logger.info(
            "WebCollector[%s] returned %d items for search %s",
            self.provider,
            len(results),
            search_id,
        )
        return results

    async def _fetch(self, client: httpx.AsyncClient, keyword: str) -> List[Dict]:
        """Dispatch to the correct provider fetch function."""
        if self.provider == "duckduckgo":
            return await _search_duckduckgo(client, keyword)
        if self.provider == "serper":
            return await _search_serper(client, keyword, self.api_key)
        if self.provider == "tavily":
            return await _search_tavily(client, keyword, self.api_key)
        if self.provider == "google":
            return await _search_google(client, keyword, self.api_key, self.google_cx)
        raise CollectorError(f"Provider '{self.provider}' is not implemented.")
