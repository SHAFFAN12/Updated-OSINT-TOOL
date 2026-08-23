"""
Mock AIAnalyzer — deterministic stand-in for the real threat-analysis
model. Produces a structured ThreatAnalysis without calling any external
service.

Reminder (spec section 11): this output is an AI ASSESSMENT, not a
verified fact. The caller (search_service / result_service) is
responsible for keeping this clearly separated from the original source
content.
"""
import asyncio
import hashlib

from app.core.logging import get_logger
from app.interfaces.analyzer import AIAnalyzer
from app.schemas.content import NormalizedContent
from app.schemas.processing import ProcessedContent
from app.schemas.analysis import ThreatAnalysis, ThreatLevel

logger = get_logger(__name__)

_LEVELS = [ThreatLevel.LOW, ThreatLevel.MEDIUM, ThreatLevel.HIGH, ThreatLevel.CRITICAL]


class MockAIAnalyzer(AIAnalyzer):
    async def analyze(self, content: NormalizedContent, processing: ProcessedContent) -> ThreatAnalysis:
        await asyncio.sleep(0)

        # Deterministic but content-dependent "randomness" so repeated runs
        # against the same mock content are stable (useful for tests).
        digest = hashlib.sha256(content.source_id.encode("utf-8")).hexdigest()
        level_index = int(digest[:2], 16) % len(_LEVELS)
        threat_level = _LEVELS[level_index]
        confidence = round(0.5 + (int(digest[2:4], 16) % 50) / 100, 2)  # 0.50 - 0.99

        result = ThreatAnalysis(
            threat_level=threat_level,
            confidence=confidence,
            summary=f"Mock analysis summary for content {content.source_id}.",
            meaning=f"This mock assessment interprets the content as {threat_level.value.lower()} risk.",
            reason=(
                f"Matched keywords {processing.matched_keywords} were found in the "
                f"processed content, driving this mock classification."
            ),
            indicators=processing.matched_keywords or ["no specific indicators (mock)"],
            recommendation="This is a mock recommendation; route to human review before acting.",
            model="mock",
        )
        logger.debug("MockAIAnalyzer: content=%s -> %s", content.source_id, threat_level.value)
        return result
