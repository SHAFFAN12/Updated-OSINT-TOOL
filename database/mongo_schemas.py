from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

class MongoAnalysisDoc(BaseModel):
    threat_level: str = "LOW"  # LOW, MEDIUM, HIGH, CRITICAL
    confidence: float = 0.85
    reason: str
    summary: str
    indicators: List[str] = []
    is_verified_fact: bool = False
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

class MongoPostCreate(BaseModel):
    source: str  # "reddit", "telegram", "web"
    source_id: str
    author: Optional[str] = None
    title: Optional[str] = None
    content: str
    cleaned_content: Optional[str] = None
    detected_language: str = "English"
    url: str
    matched_keywords: List[str] = []
    published_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    analysis: Optional[MongoAnalysisDoc] = None

class MongoPostResponse(MongoPostCreate):
    id: Optional[str] = None
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

class MongoKeywordCreate(BaseModel):
    original_keyword: str
    related_keywords: List[str] = []
    target_languages: List[str] = []
    status: str = "active"

class MongoKeywordResponse(MongoKeywordCreate):
    id: Optional[str] = None
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

class MongoUserCreate(BaseModel):
    username: str
    email: str
    password: Optional[str] = None
    role: str = "analyst"

class MongoUserResponse(BaseModel):
    id: Optional[str] = None
    username: str
    email: str
    role: str
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

class MongoDashboardStats(BaseModel):
    total_posts: int
    suspicious_posts: int
    high_threats: int
    critical_threats: int
    sources_breakdown: Dict[str, int]
    threat_distribution: Dict[str, int]
    languages_breakdown: Dict[str, int]
