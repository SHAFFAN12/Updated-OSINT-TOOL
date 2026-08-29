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
    try:
        _client = AsyncIOMotorClient(settings.mongodb_uri, serverSelectionTimeoutMS=2000)
        await _client.admin.command("ping")
        _db = _client[settings.mongodb_database]
        logger.info("MongoDB connection established (database=%s)", settings.mongodb_database)
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "MongoDB connection failed (%s). Falling back to in-memory mongomock database.",
            exc,
        )
        import mongomock_motor

        _client = mongomock_motor.AsyncMongoMockClient()
        _db = _client[settings.mongodb_database]
        logger.info("In-memory MongoDB initialized (database=%s)", settings.mongodb_database)


async def close_mongo_connection() -> None:
    global _client
    if _client is not None:
        try:
            _client.close()
        except Exception:
            pass
        logger.info("MongoDB connection closed")


def get_database() -> AsyncIOMotorDatabase:
    if _db is None:
        raise RuntimeError("Database not initialized. Call connect_to_mongo() during app startup.")
    return _db


def set_database(db: AsyncIOMotorDatabase) -> None:
    """Test-only hook to inject a fake/mock database (e.g. mongomock-motor)."""
    global _db
    _db = db
