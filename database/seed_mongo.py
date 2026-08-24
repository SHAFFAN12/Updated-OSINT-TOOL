import sys
import os
import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.mongo_connection import get_mongo_db

def seed_mongo_database():
    print("[MEMBER 7 MONGODB] Seeding sample OSINT intelligence documents into MongoDB...")
    db = get_mongo_db()

    # Check if already seeded
    if db.posts.count_documents({}) > 0:
        print("[MEMBER 7 MONGODB] Database already contains records. Skipping seed.")
        return

    # 1. Users
    users = [
        {"username": "analyst_member7", "email": "member7@osint.org", "role": "admin", "created_at": datetime.datetime.now(datetime.timezone.utc)},
        {"username": "threat_lead", "email": "lead@osint.org", "role": "analyst", "created_at": datetime.datetime.now(datetime.timezone.utc)}
    ]
    db.users.insert_many(users)

    # 2. Keywords
    keywords = [
        {
            "original_keyword": "extremist recruitment",
            "related_keywords": ["recruitment", "recruiting", "joining", "enlistment", "regiment"],
            "target_languages": ["English", "Urdu", "Sindhi", "Balochi", "Punjabi", "Arabic"],
            "status": "active",
            "created_at": datetime.datetime.now(datetime.timezone.utc)
        },
        {
            "original_keyword": "cyber attack telemetry",
            "related_keywords": ["botnet", "ddos", "c2 server", "exfiltration", "exploit"],
            "target_languages": ["English", "Russian"],
            "status": "active",
            "created_at": datetime.datetime.now(datetime.timezone.utc)
        }
    ]
    db.keywords.insert_many(keywords)

    # 3. Posts with Embedded AI Threat Analysis
    posts = [
        {
            "source": "reddit",
            "source_id": "rd_902183",
            "author": "shadow_recruiter99",
            "title": "Discussion on youth enlistment strategies in regional sectors",
            "content": "Secret channel instructions for new members joining our operational group. Send encrypted messages to register.",
            "cleaned_content": "Secret channel instructions for new members joining operational group encrypted messages register",
            "detected_language": "English",
            "url": "https://reddit.com/r/security_threats/comments/902183",
            "matched_keywords": ["recruitment", "joining"],
            "published_at": datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=2),
            "created_at": datetime.datetime.now(datetime.timezone.utc),
            "analysis": {
                "threat_level": "CRITICAL",
                "confidence": 0.94,
                "reason": "Explicit call for clandestine recruitment and encrypted onboarding detected on public subreddit.",
                "summary": "Targeted recruitment message encouraging encrypted communications for clandestine joining.",
                "indicators": ["encouraging recruitment", "clandestine communication", "call to action"],
                "is_verified_fact": False,
                "created_at": datetime.datetime.now(datetime.timezone.utc)
            }
        },
        {
            "source": "telegram",
            "source_id": "tg_channel_4091",
            "author": "Frontier_Alert_PK",
            "title": None,
            "content": "شام کے اوقات میں نین نیٹ ورک پر نوجوانوں کی شمولیت کی مہم تیز کر دی گئی ہے۔ تفصیلات کے لیے رابطہ کریں۔",
            "cleaned_content": "شام کے اوقات میں نین نیٹ ورک پر نوجوانوں کی شمولیت کی مہم تیز کر دی گئی ہے",
            "detected_language": "Urdu",
            "url": "https://t.me/frontier_alert_pk/4091",
            "matched_keywords": ["شمولیت", "مہم"],
            "published_at": datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=5),
            "created_at": datetime.datetime.now(datetime.timezone.utc),
            "analysis": {
                "threat_level": "HIGH",
                "confidence": 0.89,
                "reason": "Urdu text contains direct references to aggressive youth recruitment campaigns on regional telegram channels.",
                "summary": "Regional recruitment campaign message targeted towards local demographic in Urdu.",
                "indicators": ["Urdu language recruitment", "youth outreach", "regional threat"],
                "is_verified_fact": False,
                "created_at": datetime.datetime.now(datetime.timezone.utc)
            }
        },
        {
            "source": "web",
            "source_id": "web_article_882",
            "author": "Global Cyber Monitor",
            "title": "Analysis of Emerging Botnet Command Infrastructure",
            "content": "Security analysts detected a 400% surge in C2 IP traffic associated with Mirai-variant botnets scanning port 8080.",
            "cleaned_content": "Security analysts detected surge in C2 IP traffic associated with Mirai variant botnets scanning port 8080",
            "detected_language": "English",
            "url": "https://cyber-intel-feed.org/articles/botnet-surge-882",
            "matched_keywords": ["botnet", "c2 server"],
            "published_at": datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=8),
            "created_at": datetime.datetime.now(datetime.timezone.utc),
            "analysis": {
                "threat_level": "MEDIUM",
                "confidence": 0.91,
                "reason": "Technical report on active botnet scanning. Represents cyber telemetry threat.",
                "summary": "Public threat intelligence disclosure regarding botnet infrastructure expansion.",
                "indicators": ["botnet scanning", "C2 IP activity"],
                "is_verified_fact": True,
                "created_at": datetime.datetime.now(datetime.timezone.utc)
            }
        },
        {
            "source": "reddit",
            "source_id": "rd_441209",
            "author": "sindh_watcher",
            "title": "سنڌي ٻوليءَ ۾ نئين تنظيم جو قيام ۽ رڪنيت فارم",
            "content": "نئين باغي رڪنيت لاءِ آن لائن فارم پر ڪريو ۽ گروپ ۾ شامل ٿيو.",
            "cleaned_content": "نئين باغي رڪنيت لاءِ آن لائن فارم پر ڪريو",
            "detected_language": "Sindhi",
            "url": "https://reddit.com/r/sindh_news/comments/441209",
            "matched_keywords": ["رڪنيت", "شامل"],
            "published_at": datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=12),
            "created_at": datetime.datetime.now(datetime.timezone.utc),
            "analysis": {
                "threat_level": "HIGH",
                "confidence": 0.88,
                "reason": "Sindhi text promotes illegal membership forms and joining violent faction.",
                "summary": "Membership solicitation in Sindhi language encouraging group affiliation.",
                "indicators": ["Sindhi language solicitation", "membership form"],
                "is_verified_fact": False,
                "created_at": datetime.datetime.now(datetime.timezone.utc)
            }
        },
        {
            "source": "telegram",
            "source_id": "tg_channel_9912",
            "author": "Balochistan_Intel_Channel",
            "title": None,
            "content": "بلوچستان ئي سيمينار ۽ ميمبرشپ يان معلومات بچاء باغي لائين",
            "cleaned_content": "بلوچستان سيمينار ميمبرشپ معلومات",
            "detected_language": "Balochi",
            "url": "https://t.me/balochistan_intel/9912",
            "matched_keywords": ["ميمبرشپ", "سيمينار"],
            "published_at": datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=18),
            "created_at": datetime.datetime.now(datetime.timezone.utc),
            "analysis": {
                "threat_level": "MEDIUM",
                "confidence": 0.82,
                "reason": "Balochi text discussing local regional group seminar registration.",
                "summary": "Regional Balochi post soliciting seminar attendance.",
                "indicators": ["Balochi dialect text", "regional gathering"],
                "is_verified_fact": False,
                "created_at": datetime.datetime.now(datetime.timezone.utc)
            }
        },
        {
            "source": "web",
            "source_id": "web_news_102",
            "author": "Tech Security Weekly",
            "title": "Routine Infrastructure Vulnerability Scan Report",
            "content": "Standard monthly automated vulnerability scan completed with no zero-day vulnerabilities detected.",
            "cleaned_content": "Standard monthly automated vulnerability scan completed with no zero day vulnerabilities detected",
            "detected_language": "English",
            "url": "https://techsec.example.com/reports/scan-102",
            "matched_keywords": ["vulnerability"],
            "published_at": datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=1),
            "created_at": datetime.datetime.now(datetime.timezone.utc),
            "analysis": {
                "threat_level": "LOW",
                "confidence": 0.98,
                "reason": "Clean vulnerability scan report showing standard hygiene compliance.",
                "summary": "Routine clean security audit report.",
                "indicators": ["routine scan", "zero threat"],
                "is_verified_fact": True,
                "created_at": datetime.datetime.now(datetime.timezone.utc)
            }
        }
    ]
    db.posts.insert_many(posts)

    # 4. Search Session
    db.search_sessions.insert_one({
        "query": "extremist recruitment",
        "total_posts": len(posts),
        "suspicious_count": 4,
        "high_count": 2,
        "critical_count": 1,
        "status": "COMPLETED",
        "created_at": datetime.datetime.now(datetime.timezone.utc)
    })

    print(f"[MEMBER 7 MONGODB] Successfully seeded {len(posts)} OSINT documents with AI analysis into MongoDB!")

if __name__ == "__main__":
    seed_mongo_database()
