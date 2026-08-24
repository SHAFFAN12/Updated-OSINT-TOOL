import json
from sqlalchemy.orm import Session
from sqlalchemy import func
from database.models import User, Keyword, Post, Analysis, SearchSession
from database.schemas import UserCreate, KeywordCreate, PostCreate, AnalysisCreate

def get_users(db: Session, skip: int = 0, limit: int = 100):
    return db.query(User).offset(skip).limit(limit).all()

def create_user(db: Session, user: UserCreate):
    db_user = User(username=user.username, email=user.email, role=user.role)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def create_keyword(db: Session, keyword: KeywordCreate):
    db_kw = Keyword(
        original_keyword=keyword.original_keyword,
        related_keywords=json.dumps(keyword.related_keywords),
        target_languages=json.dumps(keyword.target_languages)
    )
    db.add(db_kw)
    db.commit()
    db.refresh(db_kw)
    return db_kw

def get_keywords(db: Session, limit: int = 50):
    keywords = db.query(Keyword).order_by(Keyword.created_at.desc()).limit(limit).all()
    result = []
    for kw in keywords:
        result.append({
            "id": kw.id,
            "original_keyword": kw.original_keyword,
            "related_keywords": kw.get_related(),
            "target_languages": kw.get_languages(),
            "status": kw.status,
            "created_at": kw.created_at
        })
    return result

def create_post(db: Session, post: PostCreate):
    db_post = Post(
        source=post.source,
        source_id=post.source_id,
        author=post.author,
        title=post.title,
        content=post.content,
        cleaned_content=post.cleaned_content or post.content,
        detected_language=post.detected_language,
        url=post.url,
        matched_keywords=json.dumps(post.matched_keywords),
        published_at=post.published_at
    )
    db.add(db_post)
    db.commit()
    db.refresh(db_post)
    return db_post

def create_analysis(db: Session, analysis: AnalysisCreate):
    db_analysis = Analysis(
        post_id=analysis.post_id,
        threat_level=analysis.threat_level,
        confidence=analysis.confidence,
        reason=analysis.reason,
        summary=analysis.summary,
        indicators=json.dumps(analysis.indicators),
        is_verified_fact=analysis.is_verified_fact
    )
    db.add(db_analysis)
    db.commit()
    db.refresh(db_analysis)
    return db_analysis

def get_posts(db: Session, source: str = None, threat_level: str = None, language: str = None, limit: int = 100):
    query = db.query(Post)
    if source and source.lower() != "all":
        query = query.filter(Post.source == source.lower())
    if language and language.lower() != "all":
        query = query.filter(Post.detected_language == language)
    if threat_level and threat_level.upper() != "ALL":
        query = query.join(Analysis).filter(Analysis.threat_level == threat_level.upper())

    posts = query.order_by(Post.published_at.desc()).limit(limit).all()
    
    formatted_posts = []
    for p in posts:
        analysis_data = None
        if p.analysis:
            analysis_data = {
                "id": p.analysis.id,
                "post_id": p.analysis.post_id,
                "threat_level": p.analysis.threat_level,
                "confidence": p.analysis.confidence,
                "reason": p.analysis.reason,
                "summary": p.analysis.summary,
                "indicators": p.analysis.get_indicators(),
                "is_verified_fact": p.analysis.is_verified_fact,
                "created_at": p.analysis.created_at
            }
        formatted_posts.append({
            "id": p.id,
            "source": p.source,
            "source_id": p.source_id,
            "author": p.author,
            "title": p.title,
            "content": p.content,
            "cleaned_content": p.cleaned_content,
            "detected_language": p.detected_language,
            "url": p.url,
            "matched_keywords": p.get_keywords(),
            "published_at": p.published_at,
            "created_at": p.created_at,
            "analysis": analysis_data
        })
    return formatted_posts

def get_dashboard_stats(db: Session):
    total_posts = db.query(Post).count()
    
    # Counts by threat level
    high_threats = db.query(Analysis).filter(Analysis.threat_level == "HIGH").count()
    critical_threats = db.query(Analysis).filter(Analysis.threat_level == "CRITICAL").count()
    medium_threats = db.query(Analysis).filter(Analysis.threat_level == "MEDIUM").count()
    low_threats = db.query(Analysis).filter(Analysis.threat_level == "LOW").count()
    
    suspicious_posts = medium_threats + high_threats + critical_threats

    # Sources breakdown
    sources_query = db.query(Post.source, func.count(Post.id)).group_by(Post.source).all()
    sources_breakdown = {s[0]: s[1] for s in sources_query}

    # Languages breakdown
    lang_query = db.query(Post.detected_language, func.count(Post.id)).group_by(Post.detected_language).all()
    languages_breakdown = {l[0]: l[1] for l in lang_query}

    return {
        "total_posts": total_posts,
        "suspicious_posts": suspicious_posts,
        "high_threats": high_threats,
        "critical_threats": critical_threats,
        "threat_distribution": {
            "LOW": low_threats,
            "MEDIUM": medium_threats,
            "HIGH": high_threats,
            "CRITICAL": critical_threats
        },
        "sources_breakdown": sources_breakdown,
        "languages_breakdown": languages_breakdown
    }
