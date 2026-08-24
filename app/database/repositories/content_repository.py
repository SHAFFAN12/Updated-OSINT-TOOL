"""Repository for the `contents` MongoDB collection."""
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.exceptions import DatabaseError
from app.core.logging import get_logger
from app.schemas.content import NormalizedContent
from app.schemas.processing import ProcessedContent

logger = get_logger(__name__)


class ContentRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self._collection = db.contents

    async def insert(self, search_id: str, content: NormalizedContent) -> str:
        content_id = uuid.uuid4().hex[:12]
        doc = {
            "_id": content_id,
            "search_id": search_id,
            "source": content.source.value,
            "source_id": content.source_id,
            "author": content.author,
            "title": content.title,
            "content": content.content,
            "url": content.url,
            "published_at": content.published_at,
            "processing": None,
            "created_at": datetime.now(timezone.utc),
        }
        try:
            await self._collection.insert_one(doc)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to insert content")
            raise DatabaseError(f"Failed to insert content: {exc}") from exc
        return content_id

    async def insert_many(self, search_id: str, contents: List[NormalizedContent]) -> List[str]:
        return [await self.insert(search_id, c) for c in contents]

    async def update_processing(self, content_id: str, processing: ProcessedContent) -> None:
        await self._collection.update_one(
            {"_id": content_id},
            {"$set": {"processing": processing.model_dump()}},
        )

    async def get(self, content_id: str) -> Optional[Dict[str, Any]]:
        return await self._collection.find_one({"_id": content_id})

    async def list_by_search(
        self,
        search_id: str,
        *,
        relevant_only: bool = False,
        skip: int = 0,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        query: Dict[str, Any] = {"search_id": search_id}
        if relevant_only:
            query["processing.is_relevant"] = True
        cursor = self._collection.find(query).skip(skip).limit(limit).sort("created_at", 1)
        return [doc async for doc in cursor]

    async def count_by_search(self, search_id: str, *, relevant_only: bool = False) -> int:
        query: Dict[str, Any] = {"search_id": search_id}
        if relevant_only:
            query["processing.is_relevant"] = True
        return await self._collection.count_documents(query)

    async def list_relevant_by_search(self, search_id: str) -> List[Dict[str, Any]]:
        cursor = self._collection.find({"search_id": search_id, "processing.is_relevant": True})
        return [doc async for doc in cursor]

    async def count_all(self) -> int:
        return await self._collection.count_documents({})

    async def count_relevant_all(self) -> int:
        return await self._collection.count_documents({"processing.is_relevant": True})

    async def source_breakdown(self) -> Dict[str, int]:
        pipeline = [{"$group": {"_id": "$source", "count": {"$sum": 1}}}]
        result = {}
        async for doc in self._collection.aggregate(pipeline):
            result[doc["_id"]] = doc["count"]
        return result

    async def language_breakdown(self) -> Dict[str, int]:
        pipeline = [
            {"$match": {"processing.language": {"$exists": True, "$ne": None}}},
            {"$group": {"_id": "$processing.language", "count": {"$sum": 1}}},
        ]
        result = {}
        async for doc in self._collection.aggregate(pipeline):
            result[doc["_id"]] = doc["count"]
        return result

    async def list_all(
        self,
        *,
        relevant_only: bool = True,
        source: Optional[str] = None,
        language: Optional[str] = None,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        query: Dict[str, Any] = {}
        if relevant_only:
            query["processing.is_relevant"] = True
        if source:
            query["source"] = source.lower()
        if language:
            query["processing.language"] = language
        if search:
            query["content"] = {"$regex": re.escape(search), "$options": "i"}
        cursor = self._collection.find(query).skip(skip).limit(limit).sort("created_at", -1)
        return [doc async for doc in cursor]
