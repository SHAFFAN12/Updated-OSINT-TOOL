"""
Schemas for search sessions — the top-level object that ties together
keyword expansion, collection, processing, and analysis for one user
query.
"""
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class SearchStatus(str, Enum):
    PENDING = "pending"
    KEYWORD_EXPANSION = "keyword_expansion"
    COLLECTING = "collecting"
    PROCESSING = "processing"
    ANALYZING = "analyzing"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"


class SearchStatistics(BaseModel):
    collected: int = 0
    relevant: int = 0
    analyzed: int = 0


class SourceStatus(BaseModel):
    """Per-collector outcome, used to determine COMPLETED vs PARTIAL vs FAILED."""

    reddit: Optional[str] = None  # "success" | "failed" | None (not run)
    telegram: Optional[str] = None
    web: Optional[str] = None


class SearchCreateRequest(BaseModel):
    keyword: str = Field(min_length=1, max_length=200)


class SearchCreateResponse(BaseModel):
    search_id: str
    keyword: str
    status: SearchStatus


class SearchStatusResponse(BaseModel):
    search_id: str
    keyword: str
    status: SearchStatus
    related_terms: List[str] = Field(default_factory=list)
    languages: List[str] = Field(default_factory=list)
    statistics: SearchStatistics = Field(default_factory=SearchStatistics)
    source_status: SourceStatus = Field(default_factory=SourceStatus)
    error: Optional[str] = None
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class SearchSessionInDB(BaseModel):
    """Full internal representation of a search session as stored in MongoDB."""

    id: str
    original_keyword: str
    related_terms: List[str] = Field(default_factory=list)
    translations: Dict[str, List[str]] = Field(default_factory=dict)
    languages: List[str] = Field(default_factory=list)
    status: SearchStatus = SearchStatus.PENDING
    statistics: SearchStatistics = Field(default_factory=SearchStatistics)
    source_status: SourceStatus = Field(default_factory=SourceStatus)
    error: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
