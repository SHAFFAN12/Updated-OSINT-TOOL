"""
MongoDB connection management using Motor (async PyMongo driver).

A single AsyncIOMotorClient is created on application startup and reused
for the lifetime of the process. Call connect_to_mongo() / close_mongo_connection()
from the FastAPI lifespan handler in main.py.
"""
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_client: Optional[AsyncIOMotorClient] = None
_db: Optional[AsyncIOMotorDatabase] = None


async def connect_to_mongo() -> None:
    global _client, _db
    settings = get_settings()
    logger.info("Connecting to MongoDB at %s", settings.mongodb_uri)
    _client = AsyncIOMotorClient(settings.mongodb_uri, serverSelectionTimeoutMS=5000)
    _db = _client[settings.mongodb_database]
    try:
        await _client.admin.command("ping")
        logger.info("MongoDB connection established (database=%s)", settings.mongodb_database)
    except Exception as exc:  # noqa: BLE001
        logger.warning("MongoDB ping failed at startup: %s. The app will still start; "
                        "requests that hit the database will fail until MongoDB is reachable.", exc)


async def close_mongo_connection() -> None:
    global _client
    if _client is not None:
        _client.close()
        logger.info("MongoDB connection closed")


def get_database() -> AsyncIOMotorDatabase:
    if _db is None:
        raise RuntimeError("Database not initialized. Call connect_to_mongo() during app startup.")
    return _db


def set_database(db: AsyncIOMotorDatabase) -> None:
    """Test-only hook to inject a fake/mock database (e.g. mongomock-motor)."""
    global _db
    _db = db
