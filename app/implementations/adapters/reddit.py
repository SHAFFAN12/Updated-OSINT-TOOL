"""Real Reddit collector adapter using Reddit's OAuth API."""

from datetime import datetime, timezone
from typing import List

import httpx

from app.core.config import get_settings
from app.core.exceptions import CollectorError
from app.core.logging import get_logger
from app.interfaces.collector import Collector
from app.schemas.content import ContentSource, NormalizedContent


logger = get_logger(__name__)


class RedditCollector(Collector):
    """Collect public Reddit posts matching the supplied keywords."""

    source = ContentSource.REDDIT

    TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
    API_BASE_URL = "https://oauth.reddit.com"

    def __init__(
        self,
        client_id: str | None = None,
        client_secret: str | None = None,
        user_agent: str | None = None,
    ):
        settings = get_settings()

        self.client_id = client_id or settings.reddit_client_id
        self.client_secret = client_secret or settings.reddit_client_secret
        self.user_agent = user_agent or settings.reddit_user_agent

        if not self.client_id or not self.client_secret:
            raise CollectorError(
                "Reddit API credentials are not configured."
            )

        if not self.user_agent:
            raise CollectorError(
                "Reddit API User-Agent is not configured."
            )

    async def _get_access_token(self, client: httpx.AsyncClient) -> str:
        """Get an OAuth access token for the Reddit API."""

        try:
            response = await client.post(
                self.TOKEN_URL,
                auth=(self.client_id, self.client_secret),
                data={
                    "grant_type": "client_credentials",
                },
                headers={
                    "User-Agent": self.user_agent,
                },
            )
        except httpx.HTTPError as exc:
            logger.exception("Failed to connect to Reddit token endpoint")
            raise CollectorError(
                "Unable to connect to Reddit authentication service."
            ) from exc

        if response.status_code != 200:
            logger.error(
                "Reddit authentication failed with status %s",
                response.status_code,
            )
            raise CollectorError(
                "Reddit authentication failed."
            )

        try:
            data = response.json()
        except ValueError as exc:
            logger.error("Reddit returned invalid token response")
            raise CollectorError(
                "Reddit authentication returned an invalid response."
            ) from exc

        access_token = data.get("access_token")

        if not access_token:
            logger.error("Reddit token response did not contain access_token")
            raise CollectorError(
                "Reddit authentication did not return an access token."
            )

        return access_token

    async def search(
        self,
        keywords: List[str],
        search_id: str,
    ) -> List[NormalizedContent]:
        """
        Search Reddit for the supplied keywords and normalize the results.
        """

        if not keywords:
            return []

        # Keep the same practical limit as the project's mock collector.
        search_keywords = [
            keyword.strip()
            for keyword in keywords[:5]
            if keyword and keyword.strip()
        ]

        if not search_keywords:
            return []

        results: List[NormalizedContent] = []
        seen_ids: set[str] = set()

        timeout = httpx.Timeout(20.0, connect=10.0)

        try:
            async with httpx.AsyncClient(
                timeout=timeout,
                follow_redirects=True,
            ) as client:
                access_token = await self._get_access_token(client)

                headers = {
                    "Authorization": f"Bearer {access_token}",
                    "User-Agent": self.user_agent,
                    "Accept": "application/json",
                }

                for keyword in search_keywords:
                    try:
                        response = await client.get(
                            f"{self.API_BASE_URL}/search",
                            headers=headers,
                            params={
                                "q": keyword,
                                "sort": "new",
                                "limit": 25,
                                "type": "link",
                                "restrict_sr": "false",
                            },
                        )
                    except httpx.HTTPError as exc:
                        logger.exception(
                            "Reddit request failed for keyword '%s'",
                            keyword,
                        )
                        raise CollectorError(
                            "Reddit search request failed."
                        ) from exc

                    if response.status_code == 429:
                        logger.error("Reddit rate limit reached")
                        raise CollectorError(
                            "Reddit rate limit reached."
                        )

                    if response.status_code != 200:
                        logger.error(
                            "Reddit search returned status %s for keyword '%s'",
                            response.status_code,
                            keyword,
                        )
                        raise CollectorError(
                            "Reddit search request failed."
                        )

                    try:
                        payload = response.json()
                    except ValueError as exc:
                        logger.error(
                            "Reddit returned invalid JSON for keyword '%s'",
                            keyword,
                        )
                        raise CollectorError(
                            "Reddit returned an invalid response."
                        ) from exc

                    children = payload.get("data", {}).get("children", [])

                    for child in children:
                        post = child.get("data", {})

                        source_id = post.get("name") or post.get("id")

                        if not source_id or source_id in seen_ids:
                            continue

                        title = post.get("title") or None
                        selftext = post.get("selftext") or ""
                        url = post.get("url") or ""

                        permalink = post.get("permalink")
                        if permalink:
                            url = f"https://www.reddit.com{permalink}"

                        content_parts = []

                        if title:
                            content_parts.append(title)

                        if selftext:
                            content_parts.append(selftext)

                        content = "\n\n".join(content_parts).strip()

                        if not content:
                            content = title or ""

                        if not url:
                            continue

                        published_at = None
                        created_utc = post.get("created_utc")

                        if created_utc:
                            try:
                                published_at = datetime.fromtimestamp(
                                    float(created_utc),
                                    tz=timezone.utc,
                                )
                            except (TypeError, ValueError, OverflowError):
                                published_at = None

                        results.append(
                            NormalizedContent(
                                source=ContentSource.REDDIT,
                                source_id=str(source_id),
                                author=post.get("author"),
                                title=title,
                                content=content,
                                url=url,
                                published_at=published_at,
                            )
                        )

                        seen_ids.add(source_id)

        except CollectorError:
            raise
        except Exception as exc:
            logger.exception(
                "Unexpected Reddit collector error for search %s",
                search_id,
            )
            raise CollectorError(
                "Reddit collection failed."
            ) from exc

        logger.info(
            "RedditCollector returned %d items for search %s",
            len(results),
            search_id,
        )

        return results