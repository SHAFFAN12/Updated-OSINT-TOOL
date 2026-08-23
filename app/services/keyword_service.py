"""STAGE 1 orchestration: keyword expansion via KeywordProvider."""
from app.core.exceptions import KeywordServiceError
from app.core.logging import get_logger
from app.interfaces.keyword_provider import KeywordProvider
from app.schemas.keyword import KeywordExpansion

logger = get_logger(__name__)


class KeywordService:
    def __init__(self, provider: KeywordProvider):
        self._provider = provider

    async def expand(self, keyword: str) -> KeywordExpansion:
        try:
            expansion = await self._provider.expand_keyword(keyword)
        except KeywordServiceError:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.exception("Keyword expansion failed for '%s'", keyword)
            raise KeywordServiceError(f"Keyword expansion failed: {exc}") from exc

        # Defensive validation in case a real provider returns something
        # that technically parses but is semantically empty.
        if not expansion.original_keyword:
            raise KeywordServiceError("Keyword provider returned an empty original_keyword")

        return expansion
