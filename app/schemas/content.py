"""
Schemas for collected content.

NormalizedContent is THE contract every collector (Reddit, Telegram, Web,
or any future source) must produce. The rest of the backend never
branches on source-specific logic — it only ever works with
NormalizedContent.
"""
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ContentSource(str, Enum):
    REDDIT = "reddit"
    TELEGRAM = "telegram"
    WEB = "web"
    FACEBOOK = "facebook"


class NormalizedContent(BaseModel):
    """
    Common normalized shape for content collected from any source.

    Required: source, source_id, content, url
    Optional: author, title, published_at
    """

    source: ContentSource
    source_id: str
    content: str
    url: str

    author: Optional[str] = None
    title: Optional[str] = None
    published_at: Optional[datetime] = None

    def dedupe_key(self) -> str:
        """A stable key used for duplicate detection across the pipeline."""
        return f"{self.source.value}:{self.source_id}"
