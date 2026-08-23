"""
STAGE 2 orchestration: AI threat analysis.

Only relevant, processed content should be sent here (expensive stage —
see spec section 8). This is intentionally a separate stage/interface from
STAGE 1 keyword expansion (see interfaces/analyzer.py vs
interfaces/keyword_provider.py).
"""
import asyncio
from typing import List, Tuple

from app.core.exceptions import AnalysisError
from app.core.logging import get_logger
from app.interfaces.analyzer import AIAnalyzer
from app.schemas.content import NormalizedContent
from app.schemas.processing import ProcessedContent
from app.schemas.analysis import ThreatAnalysis

logger = get_logger(__name__)


class AnalysisService:
    def __init__(self, analyzer: AIAnalyzer):
        self._analyzer = analyzer

    async def _analyze_one(self, content: NormalizedContent, processing: ProcessedContent):
        try:
            analysis = await self._analyzer.analyze(content, processing)
            return content, analysis
        except AnalysisError as exc:
            logger.error("Analysis failed for content %s: %s", content.source_id, exc.message)
            return content, None
        except Exception as exc:  # noqa: BLE001
            logger.exception("Unexpected analysis error for content %s", content.source_id)
            return content, None

    async def analyze_all(
        self, items: List[Tuple[NormalizedContent, ProcessedContent]]
    ) -> List[Tuple[NormalizedContent, ThreatAnalysis]]:
        tasks = [self._analyze_one(c, p) for c, p in items]
        outcomes = await asyncio.gather(*tasks)
        results = [(c, a) for c, a in outcomes if a is not None]
        logger.info("Analyzed %d/%d relevant content items successfully", len(results), len(items))
        return results
