import os
import json
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from database.mongo_config import MONGODB_URI, MONGODB_DB_NAME

class LocalFallbackMongoCollection:
    """
    In-memory / JSON persistence fallback that mimics pymongo Collection API
    when local MongoDB server is not running during local dev/testing.
    """
    def __init__(self, name, fallback_store):
        self.name = name
        self.store = fallback_store

    def insert_one(self, doc):
        if "_id" not in doc:
            doc["_id"] = str(len(self.store.get(self.name, [])) + 1)
        self.store.setdefault(self.name, []).append(doc)
        self._save()
        class Result:
            inserted_id = doc["_id"]
        return Result()

    def insert_many(self, docs):
        for doc in docs:
            self.insert_one(doc)

    def find(self, query=None, projection=None):
        items = self.store.get(self.name, [])
        if not query:
            return list(items)
        results = []
        for item in items:
            match = True
            for k, v in query.items():
                if k == "source" and item.get("source", "").lower() != str(v).lower():
                    match = False
                elif k == "detected_language" and item.get("detected_language", "").lower() != str(v).lower():
                    match = False
                elif k == "analysis.threat_level" and item.get("analysis", {}).get("threat_level", "").upper() != str(v).upper():
                    match = False
                elif k in item and item[k] != v:
                    match = False
            if match:
                results.append(item)
        return results

    def find_one(self, query=None):
        results = self.find(query)
        return results[0] if results else None

    def count_documents(self, query=None):
        return len(self.find(query))

    def create_index(self, keys, **kwargs):
        return "index_created"

    def aggregate(self, pipeline):
        # Basic aggregation handling for dashboard telemetry
        items = self.store.get(self.name, [])
        return items

    def _save(self):
        try:
            with open("osint_mongo_fallback.json", "w") as f:
                json.dump(self.store, f, default=str, indent=2)
        except Exception:
            pass

class LocalFallbackMongoDB:
    def __init__(self):
        self.store = {}
        if os.path.exists("osint_mongo_fallback.json"):
            try:
                with open("osint_mongo_fallback.json", "r") as f:
                    self.store = json.load(f)
            except Exception:
                self.store = {}
        self.posts = LocalFallbackMongoCollection("posts", self.store)
        self.keywords = LocalFallbackMongoCollection("keywords", self.store)
        self.users = LocalFallbackMongoCollection("users", self.store)
        self.analyses = LocalFallbackMongoCollection("analyses", self.store)
        self.search_sessions = LocalFallbackMongoCollection("search_sessions", self.store)

    def __getitem__(self, name):
        return LocalFallbackMongoCollection(name, self.store)

def get_mongo_client_and_db():
    """
    Attempts to connect to MongoDB. If connection fails, returns local fallback.
    """
    try:
        client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=1500)
        # Test connection ping
        client.admin.command('ping')
        db = client[MONGODB_DB_NAME]
        print(f"[MONGODB] Successfully connected to MongoDB database '{MONGODB_DB_NAME}' at {MONGODB_URI}")
        return client, db, True
    except (ConnectionFailure, ServerSelectionTimeoutError, Exception) as e:
        print(f"[MONGODB] MongoDB daemon not detected ({e}). Using Local MongoDB Fallback Store.")
        return None, LocalFallbackMongoDB(), False

mongo_client, mongo_db, is_connected = get_mongo_client_and_db()

def get_mongo_db():
    """FastAPI Dependency for MongoDB database instance"""
    return mongo_db
