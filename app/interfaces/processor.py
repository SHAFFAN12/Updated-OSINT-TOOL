"""
ContentProcessor — abstraction over the content processing / NLP layer.

Real implementation (language detection, cleaning, dedupe, relevance
filtering) belongs to the NLP team member. The backend only depends on
this interface and a MockContentProcessor for independent development.
"""
from abc import ABC, abstractmethod
from typing import List

from app.schemas.content import NormalizedContent
from app.schemas.processing import ProcessedContent


class ContentProcessor(ABC):
    @abstractmethod
    async def process(self, content: NormalizedContent, keywords: List[str]) -> ProcessedContent:
        """
        Process a single piece of normalized content against the expanded
        keyword list.

        Implementations must raise app.core.exceptions.ProcessingError on
        failure.
        """
        raise NotImplementedError
