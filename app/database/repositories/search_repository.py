"""Repository for the `search_sessions` MongoDB collection."""
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.exceptions import DatabaseError
from app.core.logging import get_logger
from app.schemas.search import SearchStatus

logger = get_logger(__name__)


class SearchRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self._collection = db.search_sessions

    async def create(self, keyword: str, languages: List[str]) -> Dict[str, Any]:
        search_id = uuid.uuid4().hex[:12]
        now = datetime.now(timezone.utc)
        doc = {
            "_id": search_id,
            "original_keyword": keyword,
            "related_terms": [],
            "translations": {},
            "languages": languages,
            "status": SearchStatus.PENDING.value,
            "statistics": {"collected": 0, "relevant": 0, "analyzed": 0},
            "source_status": {"reddit": None, "telegram": None, "facebook": None, "web": None},
            "error": None,
            "created_at": now,
            "completed_at": None,
        }
        try:
            await self._collection.insert_one(doc)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to create search session")
            raise DatabaseError(f"Failed to create search session: {exc}") from exc
        return doc

    async def get(self, search_id: str) -> Optional[Dict[str, Any]]:
        try:
            return await self._collection.find_one({"_id": search_id})
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to fetch search session %s", search_id)
            raise DatabaseError(f"Failed to fetch search session: {exc}") from exc

    async def update_status(self, search_id: str, status: SearchStatus, error: Optional[str] = None) -> None:
        update: Dict[str, Any] = {"status": status.value}
        if error is not None:
            update["error"] = error
        if status in (SearchStatus.COMPLETED, SearchStatus.FAILED, SearchStatus.PARTIAL):
            update["completed_at"] = datetime.now(timezone.utc)
        await self._collection.update_one({"_id": search_id}, {"$set": update})

    async def update_keywords(self, search_id: str, related_terms: List[str], translations: Dict[str, List[str]]) -> None:
        await self._collection.update_one(
            {"_id": search_id},
            {"$set": {"related_terms": related_terms, "translations": translations}},
        )

    async def update_source_status(self, search_id: str, source: str, status: str) -> None:
        await self._collection.update_one({"_id": search_id}, {"$set": {f"source_status.{source}": status}})

    async def update_statistics(self, search_id: str, *, collected: int = None, relevant: int = None, analyzed: int = None) -> None:
        update = {}
        if collected is not None:
            update["statistics.collected"] = collected
        if relevant is not None:
            update["statistics.relevant"] = relevant
        if analyzed is not None:
            update["statistics.analyzed"] = analyzed
        if update:
            await self._collection.update_one({"_id": search_id}, {"$set": update})

    async def list_recent(self, limit: int = 100) -> List[Dict[str, Any]]:
        cursor = self._collection.find().sort("created_at", -1).limit(limit)
        return [doc async for doc in cursor]

    async def count_all(self) -> int:
        return await self._collection.count_documents({})
