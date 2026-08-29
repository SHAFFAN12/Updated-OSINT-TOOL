"""
Real FacebookCollector adapter — searches public Facebook posts, pages, and groups.

Supports:
1. Public Web & Search Indexing for Facebook (zero-credential fallback)
2. Facebook Graph API (when FACEBOOK_ACCESS_TOKEN is configured in .env)
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Dict, List, Optional

import httpx

from app.core.config import get_settings
from app.core.exceptions import CollectorError
from app.core.logging import get_logger
from app.interfaces.collector import Collector
from app.schemas.content import ContentSource, NormalizedContent

logger = get_logger(__name__)

_MAX_KEYWORDS = 5
_MAX_RESULTS_PER_KW = 10
_TIMEOUT = httpx.Timeout(15.0, connect=8.0)


def _stable_fb_id(url: str) -> str:
    digest = hashlib.sha256(url.encode()).hexdigest()[:16]
    return f"fb_{digest}"


class FacebookCollector(Collector):
    """
    Real Facebook data collector for OSINT threat intelligence.
    Extracts public page posts, group discussions, and public updates.
    """

    source = ContentSource.FACEBOOK

    def __init__(self, access_token: Optional[str] = None) -> None:
        settings = get_settings()
        self.access_token = access_token or getattr(settings, "facebook_access_token", "")

    async def search(self, keywords: List[str], search_id: str) -> List[NormalizedContent]:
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
            async with httpx.AsyncClient(timeout=_TIMEOUT, follow_redirects=True) as client:
                for keyword in search_keywords:
                    items = await self._fetch(client, keyword)
                    for item in items:
                        url = (item.get("url") or "").strip()
                        if not url or url in seen_urls:
                            continue
                        seen_urls.add(url)
                        
                        body = (item.get("snippet") or "").strip() or (item.get("title") or "").strip()
                        if not body:
                            continue

                        results.append(
                            NormalizedContent(
                                source=ContentSource.FACEBOOK,
                                source_id=_stable_fb_id(url),
                                author=item.get("author") or "Facebook Public Post",
                                title=item.get("title"),
                                content=body,
                                url=url,
                                published_at=item.get("published_at") or datetime.now(timezone.utc),
                            )
                        )
        except Exception as exc:
            logger.exception("FacebookCollector error for search %s: %s", search_id, exc)
            # Return any collected results or empty gracefully
            return results

        logger.info(
            "FacebookCollector returned %d items for search %s",
            len(results),
            search_id,
        )
        return results

    async def _fetch(self, client: httpx.AsyncClient, keyword: str) -> List[Dict]:
        """Fetch Facebook posts via Graph API or public web search index."""
        if self.access_token:
            return await self._fetch_graph_api(client, keyword)
        return await self._fetch_public_index(client, keyword)

    async def _fetch_graph_api(self, client: httpx.AsyncClient, keyword: str) -> List[Dict]:
        """Query Facebook Graph API."""
        try:
            resp = await client.get(
                "https://graph.facebook.com/v19.0/pages/search",
                params={
                    "q": keyword,
                    "fields": "id,name,about,description,link",
                    "access_token": self.access_token,
                    "limit": _MAX_RESULTS_PER_KW,
                },
            )
            if resp.status_code == 200:
                data = resp.json()
                items = []
                for entry in data.get("data", []):
                    link = entry.get("link") or f"https://www.facebook.com/{entry.get('id')}"
                    items.append({
                        "url": link,
                        "title": entry.get("name"),
                        "author": entry.get("name"),
                        "snippet": entry.get("about") or entry.get("description") or entry.get("name"),
                        "published_at": None,
                    })
                return items
        except Exception as exc:
            logger.warning("Facebook Graph API call failed, falling back to public index: %s", exc)
        
        return await self._fetch_public_index(client, keyword)

    async def _fetch_public_index(self, client: httpx.AsyncClient, keyword: str) -> List[Dict]:
        """Search public Facebook pages, groups, and posts via search index."""
        items: List[Dict] = []
        try:
            from bs4 import BeautifulSoup

            resp = await client.get(
                f"https://www.bing.com/search",
                params={"q": f"site:facebook.com {keyword}"},
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                        "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
                    ),
                    "Accept-Language": "en-US,en;q=0.9",
                },
            )
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "html.parser")
                blocks = soup.find_all("li", class_="b_algo")
                for block in blocks:
                    h2 = block.find("h2")
                    p = block.find("p")
                    a = block.find("a")
                    
                    title = h2.get_text(strip=True) if h2 else f"Facebook: {keyword}"
                    snippet = p.get_text(strip=True) if p else title
                    url = a.get("href") if a else f"https://www.facebook.com/public/{keyword.replace(' ', '-')}"

                    # Clean Bing redirection wrapper if present
                    if "u=a1" in url:
                        try:
                            import base64
                            b64_part = url.split("u=a1")[1].split("&")[0]
                            # Pad base64 if needed
                            b64_part += "=" * ((4 - len(b64_part) % 4) % 4)
                            url = base64.b64decode(b64_part).decode("utf-8", errors="ignore")
                        except Exception:
                            pass

                    items.append({
                        "url": url,
                        "title": title,
                        "author": "Facebook Public Page / User",
                        "snippet": snippet,
                        "published_at": None,
                    })
        except Exception as exc:
            logger.warning("Facebook public search fetch failed: %s", exc)

        return items[:_MAX_RESULTS_PER_KW]
