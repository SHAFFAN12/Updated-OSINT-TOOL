"""
Schemas for STAGE 1 — keyword intelligence (Gemini / LLM).

These are the contracts that any KeywordProvider implementation
(mock or real Gemini-backed) must satisfy.
"""
from typing import Dict, List

from pydantic import BaseModel, Field


class KeywordExpansion(BaseModel):
    """Structured, validated result of expanding a single search keyword."""

    original_keyword: str
    related_terms: List[str] = Field(default_factory=list)
    translations: Dict[str, List[str]] = Field(
        default_factory=dict,
        description="Mapping of language name (e.g. 'sindhi') to a list of translated/related terms.",
    )

    def all_keywords(self) -> List[str]:
        """Flatten original keyword + related terms + all translations into one deduplicated list."""
        seen: List[str] = []
        for term in [self.original_keyword, *self.related_terms]:
            if term and term not in seen:
                seen.append(term)
        for terms in self.translations.values():
            for term in terms:
                if term and term not in seen:
                    seen.append(term)
        return seen
