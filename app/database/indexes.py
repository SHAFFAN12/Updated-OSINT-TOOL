"""Index creation for MongoDB collections. Run once on startup (idempotent)."""
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.logging import get_logger

logger = get_logger(__name__)


async def create_indexes(db: AsyncIOMotorDatabase) -> None:
    await db.search_sessions.create_index("created_at")
    await db.search_sessions.create_index("status")

    await db.contents.create_index("search_id")
    await db.contents.create_index([("search_id", 1), ("processing.is_relevant", 1)])
    await db.contents.create_index([("source", 1), ("source_id", 1)])

    await db.analyses.create_index("search_id")
    await db.analyses.create_index("content_id", unique=True)
    await db.analyses.create_index("threat_level")

    logger.info("MongoDB indexes ensured")
