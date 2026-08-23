"""
Schemas for STAGE 2 — AI threat analysis.

IMPORTANT DISTINCTION (see spec section 11): the analysis produced here is
an AI ASSESSMENT, not a verified fact. The backend must never overwrite or
conflate the original source content with this AI-generated output. Every
ThreatAnalysis is always stored and returned alongside a clear link back
to its source content, and consumers (frontend) should present it as such.
"""
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class ThreatLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ThreatAnalysis(BaseModel):
    threat_level: ThreatLevel
    confidence: float = Field(ge=0.0, le=1.0)
    summary: str
    meaning: str
    reason: str
    indicators: List[str] = Field(default_factory=list)
    recommendation: str
    model: Optional[str] = Field(
        default=None,
        description="Identifier of the model/implementation that produced this assessment, e.g. 'mock' or 'gemini'.",
    )
