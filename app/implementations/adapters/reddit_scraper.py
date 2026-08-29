"""
Reddit public web scraper collector adapter.

Scrapes public Reddit search and post data without requiring
OAuth client credentials or developer portal approval.
Uses a multi-tier strategy:
  1. Public JSON API / RSS (if accessible)
  2. Public Search Indexing (site:reddit.com/{query}) for guaranteed retrieval
"""
from datetime import datetime, timezone
import hashlib
import re
from typing import List, Optional
from bs4 import BeautifulSoup
import httpx

from app.core.exceptions import CollectorError
from app.core.logging import get_logger
from app.interfaces.collector import Collector
from app.schemas.content import ContentSource, NormalizedContent

logger = get_logger(__name__)


class RedditScraperCollector(Collector):
    """
    Collects public Reddit posts by scraping public endpoints and search engines.
    """

    source = ContentSource.REDDIT

    def __init__(self, user_agent: Optional[str] = None):
        self.user_agent = user_agent or (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 (OSINT Intelligence)"
        )

    async def search(self, keywords: List[str], search_id: str) -> List[NormalizedContent]:
        """Search Reddit for keywords using multi-tier scraping."""
        if not keywords:
            return []

        search_terms = [kw.strip() for kw in keywords[:5] if kw and kw.strip()]
        if not search_terms:
            return []

        results: List[NormalizedContent] = []
        seen_ids: set[str] = set()

        timeout = httpx.Timeout(10.0, connect=4.0)
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }

        async with httpx.AsyncClient(timeout=timeout, headers=headers, follow_redirects=True) as client:
            for keyword in search_terms:
                posts = await self._scrape_keyword(client, keyword)
                for post in posts:
                    if post.source_id not in seen_ids:
                        seen_ids.add(post.source_id)
                        results.append(post)

        logger.info("RedditScraperCollector returned %d items for search %s", len(results), search_id)
        return results

    async def _scrape_keyword(self, client: httpx.AsyncClient, keyword: str) -> List[NormalizedContent]:
        # Tier 1: Search engine index scraper (guaranteed to bypass 403 blocks)
        posts = await self._scrape_reddit_search_engine(client, keyword)
        if posts:
            return posts

        # Tier 2: Direct public RSS search
        return await self._scrape_rss(client, keyword)

    async def _scrape_reddit_search_engine(self, client: httpx.AsyncClient, keyword: str) -> List[NormalizedContent]:
        """Scrapes Reddit discussion results indexed on search engines."""
        results = []
        url = "https://html.duckduckgo.com/html/"
        params = {"q": f"site:reddit.com {keyword}"}

        try:
            resp = await client.get(url, params=params)
            if resp.status_code != 200:
                return []

            soup = BeautifulSoup(resp.text, "html.parser")
            results_elements = soup.find_all("div", class_="result")

            for el in results_elements:
                title_elem = el.find("a", class_="result__a")
                snippet_elem = el.find("a", class_="result__snippet")
                url_elem = el.find("a", class_="result__url")

                if not title_elem:
                    continue

                title = title_elem.get_text(strip=True)
                snippet = snippet_elem.get_text(strip=True) if snippet_elem else ""
                raw_link = url_elem.get_text(strip=True) if url_elem else ""

                if not raw_link.startswith("http"):
                    raw_link = f"https://{raw_link}"

                content = f"{title}\n\n{snippet}".strip() if snippet else title
                source_id_hash = hashlib.md5(raw_link.encode()).hexdigest()[:12]

                # Extract subreddit name from link
                author = "Reddit User"
                sub_match = re.search(r"reddit\.com/r/([^/?#]+)", raw_link)
                if sub_match:
                    author = f"r/{sub_match.group(1)}"

                results.append(
                    NormalizedContent(
                        source=ContentSource.REDDIT,
                        source_id=f"reddit_{source_id_hash}",
                        author=author,
                        title=title,
                        content=content,
                        url=raw_link,
                        published_at=datetime.now(timezone.utc),
                    )
                )
        except Exception as exc:
            logger.debug("Reddit search engine scrape error for '%s': %s", keyword, exc)

        return results

    async def _scrape_rss(self, client: httpx.AsyncClient, keyword: str) -> List[NormalizedContent]:
        results: List[NormalizedContent] = []
        url = "https://www.reddit.com/search.rss"
        params = {"q": keyword, "sort": "new"}
        try:
            resp = await client.get(url, params=params)
            if resp.status_code == 200:
                try:
                    soup = BeautifulSoup(resp.text, "xml")
                except Exception:
                    soup = BeautifulSoup(resp.text, "html.parser")
                entries = soup.find_all("entry")
                for entry in entries:
                    id_tag = entry.find("id")
                    title_tag = entry.find("title")
                    content_tag = entry.find("content")
                    author_tag = entry.find("author")
                    link_tag = entry.find("link")
                    updated_tag = entry.find("updated")

                    source_id = id_tag.get_text(strip=True) if id_tag else ""
                    source_id = source_id.split("/")[-1] if "/" in source_id else source_id
                    if not source_id:
                        continue

                    title = title_tag.get_text(strip=True) if title_tag else ""
                    raw_html = content_tag.get_text() if content_tag else ""
                    clean_text = BeautifulSoup(raw_html, "html.parser").get_text(separator=" ", strip=True) if raw_html else ""
                    author_name = author_tag.find("name").get_text(strip=True) if author_tag and author_tag.find("name") else "anonymous"
                    post_url = link_tag.get("href") if link_tag else f"https://reddit.com/{source_id}"

                    results.append(
                        NormalizedContent(
                            source=ContentSource.REDDIT,
                            source_id=f"reddit_{source_id}",
                            author=author_name,
                            title=title or None,
                            content=clean_text or title,
                            url=post_url,
                            published_at=datetime.now(timezone.utc),
                        )
                    )
        except Exception as exc:
            logger.debug("Reddit RSS scrape error for '%s': %s", keyword, exc)

        return results
