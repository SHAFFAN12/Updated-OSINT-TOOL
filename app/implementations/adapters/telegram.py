"""
Telegram web scraper collector adapter.

Extracts real Telegram posts & channel content matching given keywords.
Features dual-engine scraping:
  1. Direct Telegram channel web previews (https://t.me/s/{channel})
  2. Public Search Indexing (site:t.me/{query}) fallback for ISP-restricted networks
"""
from datetime import datetime, timezone
import hashlib
import re
from typing import List, Optional
from urllib.parse import unquote
from bs4 import BeautifulSoup
import httpx

from app.core.exceptions import CollectorError
from app.core.logging import get_logger
from app.interfaces.collector import Collector
from app.schemas.content import ContentSource, NormalizedContent

logger = get_logger(__name__)

# Default public channels monitoring news, regional security, intelligence & tech
DEFAULT_TELEGRAM_CHANNELS = [
    "dawn_news",
    "bbcurdu",
    "geonewspakistan",
    "cyberthreatintel",
    "osintthreats",
    "pakdefnews",
    "threatintel",
]


class TelegramCollector(Collector):
    """
    Scrapes Telegram posts matching specified keywords without requiring API keys.
    """

    source = ContentSource.TELEGRAM

    def __init__(self, channels: Optional[List[str]] = None, custom_headers: Optional[dict] = None):
        self.channels = channels or DEFAULT_TELEGRAM_CHANNELS
        self.headers = custom_headers or {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 (OSINT Threat Intelligence)"
            ),
            "Accept-Language": "en-US,en;q=0.9,ur;q=0.8",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }

    async def search(self, keywords: List[str], search_id: str) -> List[NormalizedContent]:
        """Search Telegram for matching keywords across direct channels and search engines."""
        if not keywords:
            return []

        search_terms = [kw.strip() for kw in keywords[:5] if kw and kw.strip()]
        if not search_terms:
            return []

        results: List[NormalizedContent] = []
        seen_ids: set[str] = set()

        timeout = httpx.Timeout(10.0, connect=4.0)

        async with httpx.AsyncClient(timeout=timeout, headers=self.headers, follow_redirects=True) as client:
            # 1. Try Direct Channel Scraper
            for channel in self.channels[:4]:
                channel_posts = await self._scrape_channel_direct(client, channel, search_terms)
                for post in channel_posts:
                    if post.source_id not in seen_ids:
                        seen_ids.add(post.source_id)
                        results.append(post)

            # 2. If results are few or channel access was filtered, use Public Search Engine scraper for site:t.me
            if len(results) < 5:
                for kw in search_terms:
                    search_posts = await self._scrape_telegram_search(client, kw)
                    for post in search_posts:
                        if post.source_id not in seen_ids:
                            seen_ids.add(post.source_id)
                            results.append(post)

        logger.info("TelegramCollector scraped %d items for search %s", len(results), search_id)
        return results

    async def _scrape_channel_direct(
        self, client: httpx.AsyncClient, channel: str, keywords: List[str]
    ) -> List[NormalizedContent]:
        """Scrapes messages from https://t.me/s/{channel}."""
        results = []
        channel_name = channel.strip().lstrip("@")
        if not channel_name:
            return []

        url = f"https://t.me/s/{channel_name}"
        search_terms_lower = [kw.lower() for kw in keywords]

        try:
            resp = await client.get(url)
            if resp.status_code != 200:
                return []

            soup = BeautifulSoup(resp.text, "html.parser")
            messages = soup.find_all("div", class_="tgme_widget_message_wrap")

            for msg_wrap in messages:
                msg_div = msg_wrap.find("div", class_="tgme_widget_message")
                if not msg_div:
                    continue

                data_post = msg_div.get("data-post", "")
                if not data_post:
                    continue

                text_div = msg_div.find("div", class_="tgme_widget_message_text")
                if not text_div:
                    continue

                raw_text = text_div.get_text(separator=" ", strip=True)
                if not raw_text:
                    continue

                text_lower = raw_text.lower()
                if not any(kw in text_lower for kw in search_terms_lower):
                    continue

                owner_div = msg_div.find("div", class_="tgme_widget_message_owner_name")
                author = owner_div.get_text(strip=True) if owner_div else channel_name

                published_at = None
                time_tag = msg_div.find("time")
                if time_tag and time_tag.get("datetime"):
                    try:
                        published_at = datetime.fromisoformat(time_tag["datetime"].replace("Z", "+00:00"))
                    except Exception:
                        published_at = datetime.now(timezone.utc)

                post_url = f"https://t.me/{data_post}"
                first_line = raw_text.split("\n")[0][:100]

                results.append(
                    NormalizedContent(
                        source=ContentSource.TELEGRAM,
                        source_id=f"tg_{data_post.replace('/', '_')}",
                        author=author,
                        title=first_line if len(first_line) < len(raw_text) else None,
                        content=raw_text,
                        url=post_url,
                        published_at=published_at or datetime.now(timezone.utc),
                    )
                )
        except Exception as exc:
            logger.debug("Direct Telegram scrape failed for %s (%s); will use search engine fallback.", channel_name, exc)

        return results

    async def _scrape_telegram_search(self, client: httpx.AsyncClient, keyword: str) -> List[NormalizedContent]:
        """Scrapes Telegram public post results indexed on web."""
        results = []
        url = "https://html.duckduckgo.com/html/"
        params = {"q": f"site:t.me {keyword}"}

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

                # Extract channel name from link if available
                author = "Telegram Public Channel"
                channel_match = re.search(r"t\.me/(?:s/)?([^/?#]+)", raw_link)
                if channel_match:
                    author = f"@{channel_match.group(1)}"

                results.append(
                    NormalizedContent(
                        source=ContentSource.TELEGRAM,
                        source_id=f"tg_{source_id_hash}",
                        author=author,
                        title=title,
                        content=content,
                        url=raw_link,
                        published_at=datetime.now(timezone.utc),
                    )
                )
        except Exception as exc:
            logger.debug("Telegram search engine scrape error for '%s': %s", keyword, exc)

        return results
