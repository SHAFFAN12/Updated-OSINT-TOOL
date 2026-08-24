import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.mongo_connection import get_mongo_db

def init_mongo_indexes():
    print("[MEMBER 7 MONGODB] Initializing MongoDB collections & indexes...")
    db = get_mongo_db()
    
    try:
        # Create indexes on posts collection
        db.posts.create_index([("source", 1)])
        db.posts.create_index([("detected_language", 1)])
        db.posts.create_index([("analysis.threat_level", 1)])
        db.posts.create_index([("published_at", -1)])
        db.posts.create_index([("content", "text"), ("title", "text")])

        # Create indexes on keywords
        db.keywords.create_index([("original_keyword", 1)])
        
        # Create indexes on users
        db.users.create_index([("username", 1)], unique=True)
        
        print("[MEMBER 7 MONGODB] Successfully initialized all MongoDB indexes!")
    except Exception as e:
        print(f"[MEMBER 7 MONGODB] Note on index setup: {e}")

if __name__ == "__main__":
    init_mongo_indexes()
