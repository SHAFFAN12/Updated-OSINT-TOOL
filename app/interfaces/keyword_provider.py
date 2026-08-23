"""
KeywordProvider — abstraction over STAGE 1 (Gemini / LLM keyword
intelligence).

The backend never hard-codes Gemini's internal prompt logic. It only
depends on this interface. Swap MockKeywordProvider for a real
GeminiKeywordProvider without touching SearchService.
"""
from abc import ABC, abstractmethod

from app.schemas.keyword import KeywordExpansion


class KeywordProvider(ABC):
    @abstractmethod
    async def expand_keyword(self, keyword: str) -> KeywordExpansion:
        """
        Expand a raw user keyword into related terms and multilingual
        translations.

        Implementations must raise app.core.exceptions.KeywordServiceError
        on failure rather than letting arbitrary exceptions propagate.
        """
        raise NotImplementedError
