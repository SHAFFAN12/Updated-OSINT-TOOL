from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from database.mongo_schemas import MongoPostCreate, MongoKeywordCreate, MongoUserCreate, MongoDashboardStats

def get_mongo_posts(db, source: Optional[str] = None, threat_level: Optional[str] = None, language: Optional[str] = None, search: Optional[str] = None, limit: int = 100):
    query = {}
    if source and source.lower() != "all":
        query["source"] = source.lower()
    if language and language.lower() != "all":
        query["detected_language"] = language
    if threat_level and threat_level.upper() != "ALL":
        query["analysis.threat_level"] = threat_level.upper()
    
    docs = db.posts.find(query)
    results = []
    for d in docs:
        d_copy = dict(d)
        d_copy["id"] = str(d_copy.get("_id", d_copy.get("id", "")))
        if search:
            s_low = search.lower()
            content_match = s_low in d_copy.get("content", "").lower()
            title_match = s_low in (d_copy.get("title") or "").lower()
            kw_match = any(s_low in k.lower() for k in d_copy.get("matched_keywords", []))
            if not (content_match or title_match or kw_match):
                continue
        results.append(d_copy)
    return results[:limit]

def create_mongo_post(db, post: MongoPostCreate):
    doc = post.dict()
    doc["created_at"] = datetime.now(timezone.utc)
    res = db.posts.insert_one(doc)
    doc["id"] = str(res.inserted_id)
    return doc

def create_mongo_keyword(db, kw: MongoKeywordCreate):
    doc = kw.dict()
    doc["created_at"] = datetime.now(timezone.utc)
    res = db.keywords.insert_one(doc)
    doc["id"] = str(res.inserted_id)
    return doc

def get_mongo_keywords(db, limit: int = 50):
    docs = db.keywords.find({})
    results = []
    for d in docs:
        d_copy = dict(d)
        d_copy["id"] = str(d_copy.get("_id", d_copy.get("id", "")))
        results.append(d_copy)
    return results[:limit]

def get_mongo_dashboard_stats(db) -> Dict[str, Any]:
    all_posts = list(db.posts.find({}))
    total_posts = len(all_posts)
    
    threat_dist = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
    sources_dist = {"reddit": 0, "telegram": 0, "web": 0}
    languages_dist = {}
    
    suspicious_count = 0
    high_count = 0
    critical_count = 0
    
    for p in all_posts:
        src = p.get("source", "web").lower()
        sources_dist[src] = sources_dist.get(src, 0) + 1
        
        lang = p.get("detected_language", "English")
        languages_dist[lang] = languages_dist.get(lang, 0) + 1
        
        analysis = p.get("analysis", {})
        lvl = analysis.get("threat_level", "LOW").upper()
        if lvl in threat_dist:
            threat_dist[lvl] += 1
        
        if lvl in ["MEDIUM", "HIGH", "CRITICAL"]:
            suspicious_count += 1
        if lvl == "HIGH":
            high_count += 1
        elif lvl == "CRITICAL":
            critical_count += 1

    return {
        "total_posts": total_posts,
        "suspicious_posts": suspicious_count,
        "high_threats": high_count,
        "critical_threats": critical_count,
        "threat_distribution": threat_dist,
        "sources_breakdown": sources_dist,
        "languages_breakdown": languages_dist
    }
