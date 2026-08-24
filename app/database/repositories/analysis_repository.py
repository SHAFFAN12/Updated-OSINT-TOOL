"""Repository for the `analyses` MongoDB collection."""
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.exceptions import DatabaseError
from app.core.logging import get_logger
from app.schemas.analysis import ThreatAnalysis

logger = get_logger(__name__)


class AnalysisRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self._collection = db.analyses

    async def insert(self, search_id: str, content_id: str, analysis: ThreatAnalysis) -> str:
        analysis_id = uuid.uuid4().hex[:12]
        doc = {
            "_id": analysis_id,
            "content_id": content_id,
            "search_id": search_id,
            "threat_level": analysis.threat_level.value,
            "confidence": analysis.confidence,
            "summary": analysis.summary,
            "meaning": analysis.meaning,
            "reason": analysis.reason,
            "indicators": analysis.indicators,
            "recommendation": analysis.recommendation,
            "model": analysis.model,
            "created_at": datetime.now(timezone.utc),
        }
        try:
            await self._collection.insert_one(doc)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to insert analysis")
            raise DatabaseError(f"Failed to insert analysis: {exc}") from exc
        return analysis_id

    async def get_by_content(self, content_id: str) -> Optional[Dict[str, Any]]:
        return await self._collection.find_one({"content_id": content_id})

    async def list_by_search(self, search_id: str) -> List[Dict[str, Any]]:
        cursor = self._collection.find({"search_id": search_id})
        return [doc async for doc in cursor]

    async def count_all(self) -> int:
        return await self._collection.count_documents({})

    async def threat_level_breakdown(self) -> Dict[str, int]:
        pipeline = [{"$group": {"_id": "$threat_level", "count": {"$sum": 1}}}]
        result = {}
        async for doc in self._collection.aggregate(pipeline):
            result[doc["_id"]] = doc["count"]
        return result

    async def get_by_content_ids(self, content_ids: List[str]) -> Dict[str, Dict[str, Any]]:
        cursor = self._collection.find({"content_id": {"$in": content_ids}})
        return {doc["content_id"]: doc async for doc in cursor}

    async def count_by_threat_level(self, level: str) -> int:
        return await self._collection.count_documents({"threat_level": level})
