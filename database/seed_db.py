import sys
import os
import datetime
import json

# Add parent directory to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import SessionLocal, engine, Base
from database.models import User, Keyword, Post, Analysis, SearchSession

def seed_database():
    print("[MEMBER 7 DB] Seeding initial OSINT data into PostgreSQL / database...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Check if already seeded
        if db.query(Post).count() > 0:
            print("[MEMBER 7 DB] Database already contains records. Skipping seed.")
            return

        # 1. Seed Analyst Users
        users = [
            User(username="analyst_member7", email="member7@osint.org", role="admin"),
            User(username="threat_lead", email="lead@osint.org", role="analyst"),
        ]
        db.add_all(users)

        # 2. Seed Keywords
        keywords = [
            Keyword(
                original_keyword="extremist recruitment",
                related_keywords=json.dumps(["recruitment", "recruiting", "joining", "enlistment", "regiment"]),
                target_languages=json.dumps(["English", "Urdu", "Sindhi", "Balochi", "Punjabi"]),
                status="active"
            ),
            Keyword(
                original_keyword="cyber attack telemetry",
                related_keywords=json.dumps(["botnet", "ddos", "c2 server", "exfiltration", "exploit"]),
                target_languages=json.dumps(["English", "Russian"]),
                status="active"
            )
        ]
        db.add_all(keywords)
        db.commit()

        # 3. Seed Posts & AI Threat Analyses
        sample_posts_data = [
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
                "published_at": datetime.datetime.utcnow() - datetime.timedelta(hours=2),
                "analysis": {
                    "threat_level": "CRITICAL",
                    "confidence": 0.94,
                    "reason": "Explicit call for clandestine recruitment and encrypted onboarding detected on public subreddit.",
                    "summary": "Targeted recruitment message encouraging encrypted communications for clandestine joining.",
                    "indicators": ["encouraging recruitment", "clandestine communication", "call to action"],
                    "is_verified_fact": False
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
                "published_at": datetime.datetime.utcnow() - datetime.timedelta(hours=5),
                "analysis": {
                    "threat_level": "HIGH",
                    "confidence": 0.89,
                    "reason": "Urdu text contains direct references to aggressive youth recruitment campaigns on regional telegram channels.",
                    "summary": "Regional recruitment campaign message targeted towards local demographic in Urdu.",
                    "indicators": ["Urdu language recruitment", "youth outreach", "regional threat"],
                    "is_verified_fact": False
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
                "published_at": datetime.datetime.utcnow() - datetime.timedelta(hours=8),
                "analysis": {
                    "threat_level": "MEDIUM",
                    "confidence": 0.91,
                    "reason": "Technical report on active botnet scanning. Represents cyber telemetry threat.",
                    "summary": "Public threat intelligence disclosure regarding botnet infrastructure expansion.",
                    "indicators": ["botnet scanning", "C2 IP activity"],
                    "is_verified_fact": True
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
                "published_at": datetime.datetime.utcnow() - datetime.timedelta(hours=12),
                "analysis": {
                    "threat_level": "HIGH",
                    "confidence": 0.88,
                    "reason": "Sindhi text promotes illegal membership forms and joining violent faction.",
                    "summary": "Membership solicitation in Sindhi language encouraging group affiliation.",
                    "indicators": ["Sindhi language solicitation", "membership form"],
                    "is_verified_fact": False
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
                "published_at": datetime.datetime.utcnow() - datetime.timedelta(hours=18),
                "analysis": {
                    "threat_level": "MEDIUM",
                    "confidence": 0.82,
                    "reason": "Balochi text discussing local regional group seminar registration.",
                    "summary": "Regional Balochi post soliciting seminar attendance.",
                    "indicators": ["Balochi dialect text", "regional gathering"],
                    "is_verified_fact": False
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
                "published_at": datetime.datetime.utcnow() - datetime.timedelta(days=1),
                "analysis": {
                    "threat_level": "LOW",
                    "confidence": 0.98,
                    "reason": "Clean vulnerability scan report showing standard hygiene compliance.",
                    "summary": "Routine clean security audit report.",
                    "indicators": ["routine scan", "zero threat"],
                    "is_verified_fact": True
                }
            }
        ]

        for pdata in sample_posts_data:
            analysis_info = pdata.pop("analysis")
            db_post = Post(
                source=pdata["source"],
                source_id=pdata["source_id"],
                author=pdata["author"],
                title=pdata["title"],
                content=pdata["content"],
                cleaned_content=pdata["cleaned_content"],
                detected_language=pdata["detected_language"],
                url=pdata["url"],
                matched_keywords=json.dumps(pdata["matched_keywords"]),
                published_at=pdata["published_at"]
            )
            db.add(db_post)
            db.commit()
            db.refresh(db_post)

            db_analysis = Analysis(
                post_id=db_post.id,
                threat_level=analysis_info["threat_level"],
                confidence=analysis_info["confidence"],
                reason=analysis_info["reason"],
                summary=analysis_info["summary"],
                indicators=json.dumps(analysis_info["indicators"]),
                is_verified_fact=analysis_info["is_verified_fact"]
            )
            db.add(db_analysis)

        # 4. Seed Search Session
        session = SearchSession(
            query="extremist recruitment",
            total_posts=len(sample_posts_data),
            suspicious_count=4,
            high_count=2,
            critical_count=1,
            status="COMPLETED"
        )
        db.add(session)
        db.commit()

        print(f"[MEMBER 7 DB] Successfully seeded {len(sample_posts_data)} posts and AI analyses into database!")

    except Exception as e:
        db.rollback()
        print(f"[MEMBER 7 DB] Error seeding database: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
