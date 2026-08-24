import datetime
import json
from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from database.connection import Base

class User(Base):
    """Member 7: PostgreSQL User Model"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=True)
    role = Column(String(20), default="analyst")
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))


class Keyword(Base):
    """Member 7: PostgreSQL Keyword Intelligence Model"""
    __tablename__ = "keywords"

    id = Column(Integer, primary_key=True, index=True)
    original_keyword = Column(String(255), index=True, nullable=False)
    related_keywords = Column(Text, default="[]")  # JSON String of string[]
    target_languages = Column(Text, default="[]")  # JSON String of string[]
    status = Column(String(50), default="active")
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    def get_related(self):
        try:
            return json.loads(self.related_keywords)
        except Exception:
            return []

    def get_languages(self):
        try:
            return json.loads(self.target_languages)
        except Exception:
            return []


class Post(Base):
    """
    Member 7: PostgreSQL Normalized Post Model
    Stores normalized OSINT collected data from Reddit, Telegram, and Web
    """
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, index=True)
    source = Column(String(50), index=True, nullable=False)  # "reddit", "telegram", "web"
    source_id = Column(String(100), index=True, nullable=False)
    author = Column(String(100), nullable=True)
    title = Column(String(255), nullable=True)
    content = Column(Text, nullable=False)  # Original evidence
    cleaned_content = Column(Text, nullable=True)  # Cleaned text
    detected_language = Column(String(50), default="English", index=True)
    url = Column(String(500), nullable=False)
    matched_keywords = Column(Text, default="[]")  # JSON list of matched keywords
    published_at = Column(DateTime, default=datetime.datetime.utcnow)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    # One-to-one or One-to-many relationship with Analysis
    analysis = relationship("Analysis", back_populates="post", uselist=False, cascade="all, delete-orphan")

    def get_keywords(self):
        try:
            return json.loads(self.matched_keywords)
        except Exception:
            return []


class Analysis(Base):
    """
    Member 7: PostgreSQL AI Threat Analysis Model
    Stores Gemini AI threat classification assessment & reasoning
    """
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id"), unique=True, nullable=False)
    threat_level = Column(String(20), index=True, nullable=False)  # LOW, MEDIUM, HIGH, CRITICAL
    confidence = Column(Float, nullable=False, default=0.85)
    reason = Column(Text, nullable=False)
    summary = Column(Text, nullable=False)
    indicators = Column(Text, default="[]")  # JSON string array of risk indicators
    is_verified_fact = Column(Boolean, default=False)  # Distinguishes AI assessment from verified facts
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    # Relationship back to Post
    post = relationship("Post", back_populates="analysis")

    def get_indicators(self):
        try:
            return json.loads(self.indicators)
        except Exception:
            return []


class SearchSession(Base):
    """Member 7: PostgreSQL Search Session Log Model"""
    __tablename__ = "search_sessions"

    id = Column(Integer, primary_key=True, index=True)
    query = Column(String(255), nullable=False)
    total_posts = Column(Integer, default=0)
    suspicious_count = Column(Integer, default=0)
    high_count = Column(Integer, default=0)
    critical_count = Column(Integer, default=0)
    status = Column(String(50), default="COMPLETED")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
