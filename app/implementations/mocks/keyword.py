"""Mock KeywordProvider — deterministic, offline stand-in for Gemini/LLM."""
import asyncio

from app.core.config import get_settings
from app.core.logging import get_logger
from app.interfaces.keyword_provider import KeywordProvider
from app.schemas.keyword import KeywordExpansion

logger = get_logger(__name__)

# Deterministic "translation" — real implementation replaces this with a
# real Gemini call. This just deterministically tags the keyword per
# language so the pipeline has multiple distinct strings to work with.
_LANGUAGE_SUFFIX = {
    "sindhi": "sd",
    "pashto": "ps",
    "punjabi": "pa",
    "saraiki": "skr",
}


class MockKeywordProvider(KeywordProvider):
    async def expand_keyword(self, keyword: str) -> KeywordExpansion:
        await asyncio.sleep(0)  # simulate async I/O without real delay
        settings = get_settings()
        keyword_clean = keyword.strip().lower()

        related_terms = [
            keyword_clean,
            f"{keyword_clean}s",
            f"related to {keyword_clean}",
            f"{keyword_clean} activity",
        ]

        translations = {}
        for lang in settings.target_languages_list:
            suffix = _LANGUAGE_SUFFIX.get(lang, lang[:3])
            translations[lang] = [
                f"{keyword_clean}_{suffix}_1",
                f"{keyword_clean}_{suffix}_2",
            ]

        logger.info("MockKeywordProvider expanded keyword '%s'", keyword_clean)

        return KeywordExpansion(
            original_keyword=keyword,
            related_terms=related_terms,
            translations=translations,
        )
