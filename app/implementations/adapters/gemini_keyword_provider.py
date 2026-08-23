import logging
from typing import Iterable
from pydantic import BaseModel, Field

from google import genai
from google.genai import types

from app.core.exceptions import KeywordServiceError
from app.interfaces.keyword_provider import KeywordProvider
from app.schemas.keyword import KeywordExpansion


logger = logging.getLogger(__name__)

class GeminiTranslations(BaseModel):
    urdu: list[str] = Field(default_factory=list)
    sindhi: list[str] = Field(default_factory=list)
    pashto: list[str] = Field(default_factory=list)
    punjabi: list[str] = Field(default_factory=list)
    saraiki: list[str] = Field(default_factory=list)


class GeminiKeywordExpansion(BaseModel):
    original_keyword: str
    related_terms: list[str] = Field(default_factory=list)
    translations: GeminiTranslations

class GeminiKeywordProvider(KeywordProvider):
    """
    Real Gemini implementation of the KeywordProvider interface.

    This adapter is responsible only for:
    - Sending keyword-expansion requests to Gemini
    - Returning a KeywordExpansion object
    - Converting Gemini/provider failures into KeywordServiceError

    It does NOT:
    - access MongoDB
    - call Reddit/Telegram/Web
    - create API routes
    - contain business orchestration logic
    """

    def __init__(
        self,
        api_key: str,
        target_languages: Iterable[str],
        model: str = "gemini-3.6-flash",
    ) -> None:
        if not api_key:
            raise KeywordServiceError(
                "GEMINI_API_KEY is not configured."
            )

        self.client = genai.Client(api_key=api_key)
        self.target_languages = [
            language.strip().lower()
            for language in target_languages
            if language.strip()
        ]
        self.model = model

    async def expand_keyword(self, keyword: str) -> KeywordExpansion:
        keyword = keyword.strip()

        if not keyword:
            raise KeywordServiceError(
                "Keyword cannot be empty."
            )

        languages = ", ".join(self.target_languages)

        prompt = f"""
You are a multilingual keyword-intelligence component for an
authorized public-source threat monitoring system.

The user's search keyword is:

"{keyword}"

Expand this keyword for use in public-source search.

Requirements:

1. Preserve the original keyword exactly.
2. Generate relevant related terms, aliases, spelling variants,
   and closely related search expressions.
3. Do not generate unrelated concepts.
4. Translate the keyword and useful search variants into these
   languages:

   {languages}

5. The translations should be useful for searching public content,
   not merely literal word-for-word translations.
6. Keep translations linguistically appropriate to each language.
7. Do not perform threat analysis.
8. Do not classify the keyword as dangerous or safe.
9. Do not invent people, organizations, events, locations, or facts.
10. Keep the number of terms practical for downstream search.

Return the result according to the provided structured schema.
"""

        try:
            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.2,
                    response_mime_type="application/json",
                    response_schema=GeminiKeywordExpansion,
                ),
            )

            if not response.text:
                raise KeywordServiceError(
                    "Gemini returned an empty response."
                )

            gemini_result = GeminiKeywordExpansion.model_validate_json(
    response.text
)

            result = KeywordExpansion(
                original_keyword=gemini_result.original_keyword,
                related_terms=gemini_result.related_terms,
                translations={
                        "urdu": gemini_result.translations.urdu,
                        "sindhi": gemini_result.translations.sindhi,
                        "pashto": gemini_result.translations.pashto,
                        "punjabi": gemini_result.translations.punjabi,
                        "saraiki": gemini_result.translations.saraiki,
                    },
                )

            return self._normalize_result(
                original_keyword=keyword,
                result=result,
                )

        except KeywordServiceError:
            raise

        except Exception as exc:
            logger.exception(
        "Gemini keyword expansion failed for keyword=%r: %s",
        keyword,
        exc,
        )

            raise KeywordServiceError(
                f"Gemini keyword expansion failed: {type(exc).__name__}: {exc}"
            ) from exc

    def _normalize_result(
        self,
        original_keyword: str,
        result: KeywordExpansion,
    ) -> KeywordExpansion:
        """
        Normalize Gemini output so downstream collectors receive
        predictable data.
        """

        related_terms = self._clean_terms(
            result.related_terms,
            exclude=[original_keyword],
        )

        translations = {}

        for language in self.target_languages:
            terms = result.translations.get(language, [])

            translations[language] = self._clean_terms(
                terms,
                exclude=[original_keyword, *related_terms],
            )

        return KeywordExpansion(
            original_keyword=original_keyword,
            related_terms=related_terms,
            translations=translations,
        )

    @staticmethod
    def _clean_terms(
        terms: Iterable[str],
        exclude: Iterable[str] = (),
    ) -> list[str]:
        """
        Remove empty values, whitespace, duplicates and excluded
        terms while preserving order.
        """

        excluded = {
            term.strip().casefold()
            for term in exclude
            if term and term.strip()
        }

        cleaned: list[str] = []
        seen: set[str] = set()

        for term in terms:
            if not isinstance(term, str):
                continue

            value = " ".join(term.split())

            if not value:
                continue

            normalized = value.casefold()

            if normalized in excluded:
                continue

            if normalized in seen:
                continue

            seen.add(normalized)
            cleaned.append(value)

        return cleaned