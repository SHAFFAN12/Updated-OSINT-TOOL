"""
Response schemas exposed to the frontend for analyzed results.

These are the "clean API response" shapes described in spec section 12 —
internal storage documents get transformed into these before leaving the
backend.
"""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.analysis import ThreatLevel
from app.schemas.content import ContentSource


class ResultItem(BaseModel):
    content_id: str
    source: ContentSource
    author: Optional[str] = None
    title: Optional[str] = None
    content: str  # ORIGINAL content — never overwritten by AI output
    url: str
    published_at: Optional[datetime] = None

    language: Optional[str] = None
    matched_keywords: List[str] = Field(default_factory=list)

    # AI assessment — explicitly distinct from the source content above.
    threat_level: Optional[ThreatLevel] = None
    confidence: Optional[float] = None
    summary: Optional[str] = None
    meaning: Optional[str] = None
    reason: Optional[str] = None
    indicators: List[str] = Field(default_factory=list)
    recommendation: Optional[str] = None
    analysis_model: Optional[str] = None


class ResultsPage(BaseModel):
    items: List[ResultItem]
    page: int
    page_size: int
    total: int
    has_next: bool


class AnalyticsOverview(BaseModel):
    total_searches: int
    total_content_collected: int
    total_relevant_content: int
    total_analyzed: int
    threat_level_breakdown: dict = Field(default_factory=dict)
    source_breakdown: dict = Field(default_factory=dict)
