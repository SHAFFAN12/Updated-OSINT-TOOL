"""
Schemas for the CONTENT PROCESSING / NLP layer.

ProcessedContent is produced by any ContentProcessor implementation
(mock or real NLP). The original NormalizedContent is never overwritten —
cleaned_content is stored alongside it, not in place of it.
"""
from typing import List, Optional

from pydantic import BaseModel, Field


class ProcessedContent(BaseModel):
    is_relevant: bool
    language: Optional[str] = None
    cleaned_content: str
    matched_keywords: List[str] = Field(default_factory=list)
    duplicate: bool = False
