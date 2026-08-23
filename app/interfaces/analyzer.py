"""
AIAnalyzer — abstraction over STAGE 2 (AI threat analysis model).

This is a distinct stage from keyword expansion (STAGE 1 / KeywordProvider)
and must not be conflated with it. Only relevant, processed content is
sent here (see spec section 8).
"""
from abc import ABC, abstractmethod

from app.schemas.content import NormalizedContent
from app.schemas.processing import ProcessedContent
from app.schemas.analysis import ThreatAnalysis


class AIAnalyzer(ABC):
    @abstractmethod
    async def analyze(self, content: NormalizedContent, processing: ProcessedContent) -> ThreatAnalysis:
        """
        Produce a structured threat analysis for a single piece of
        relevant content.

        Implementations must raise app.core.exceptions.AnalysisError on
        failure.
        """
        raise NotImplementedError
