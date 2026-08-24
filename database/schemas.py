from pydantic import BaseModel, HttpUrl
from typing import List, Optional
from datetime import datetime

class UserBase(BaseModel):
    username: str
    email: str
    role: Optional[str] = "analyst"

class UserCreate(UserBase):
    pass

class UserResponse(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class KeywordBase(BaseModel):
    original_keyword: str
    related_keywords: List[str] = []
    target_languages: List[str] = []

class KeywordCreate(KeywordBase):
    pass

class KeywordResponse(BaseModel):
    id: int
    original_keyword: str
    related_keywords: List[str]
    target_languages: List[str]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class AnalysisBase(BaseModel):
    threat_level: str
    confidence: float
    reason: str
    summary: str
    indicators: List[str] = []
    is_verified_fact: Optional[bool] = False

class AnalysisCreate(AnalysisBase):
    post_id: int

class AnalysisResponse(AnalysisBase):
    id: int
    post_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class PostBase(BaseModel):
    source: str
    source_id: str
    author: Optional[str] = None
    title: Optional[str] = None
    content: str
    cleaned_content: Optional[str] = None
    detected_language: str = "English"
    url: str
    matched_keywords: List[str] = []
    published_at: Optional[datetime] = None

class PostCreate(PostBase):
    pass

class PostResponse(PostBase):
    id: int
    created_at: datetime
    analysis: Optional[AnalysisResponse] = None

    class Config:
        from_attributes = True


class DashboardStatsResponse(BaseModel):
    total_posts: int
    suspicious_posts: int
    high_threats: int
    critical_threats: int
    sources_breakdown: dict
    threat_distribution: dict
    languages_breakdown: dict
