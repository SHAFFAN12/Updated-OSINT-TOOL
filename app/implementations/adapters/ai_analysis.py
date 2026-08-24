"""
Gemini-backed contextual threat-analysis adapter.

Only this adapter talks to Gemini. Keyword generation, language detection,
cleaning, collectors, persistence, and frontend concerns remain outside it.
"""
from __future__ import annotations

import json
import logging
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from app.core.exceptions import AnalysisError
from app.interfaces.analyzer import AIAnalyzer
from app.schemas.analysis import ThreatAnalysis, ThreatLevel
from app.schemas.content import NormalizedContent
from app.schemas.processing import ProcessedContent

logger = logging.getLogger(__name__)


class GeminiThreatResponse(BaseModel):
    threat_level: ThreatLevel
    confidence: float = Field(ge=0.0, le=1.0)
    summary: str
    meaning: str
    reason: str
    indicators: list[str] = Field(default_factory=list)
    recommendation: str


class RealAIAnalyzer(AIAnalyzer):
    """
    Real Gemini implementation of AIAnalyzer.

    The constructor accepts an injectable client so tests can provide a fake
    Gemini client and never require credentials or network access.
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gemini-3.6-flash",
        client: Any | None = None,
    ) -> None:
        self._injected_client = client is not None
        if client is None:
            if not api_key:
                raise AnalysisError("GEMINI_API_KEY is not configured.")
            try:
                from google import genai

                client = genai.Client(api_key=api_key)
            except Exception as exc:
                logger.exception("Unable to initialize Gemini client.")
                raise AnalysisError("Unable to initialize AI analysis service.") from exc

        self.client = client
        self.model = model

    async def analyze(
        self,
        content: NormalizedContent,
        processing: ProcessedContent,
    ) -> ThreatAnalysis:
        if not isinstance(content, NormalizedContent):
            raise AnalysisError("Content must be a NormalizedContent instance.")
        if not isinstance(processing, ProcessedContent):
            raise AnalysisError("Processing result must be a ProcessedContent instance.")
        if not processing.is_relevant:
            raise AnalysisError("Only relevant processed content should be analyzed.")

        prompt = self._build_prompt(content, processing)

        try:
            request = {
                "model": self.model,
                "contents": prompt,
            }
            if not self._injected_client:
                from google.genai import types

                request["config"] = types.GenerateContentConfig(
                    temperature=0.1,
                    response_mime_type="application/json",
                    response_schema=GeminiThreatResponse,
                )

            response = await self.client.aio.models.generate_content(**request)
        except Exception as exc:
            logger.exception("Gemini threat analysis request failed.")
            raise AnalysisError("AI threat analysis service failed.") from exc

        text = getattr(response, "text", None)
        if not text:
            raise AnalysisError("AI analysis returned an empty response.")

        try:
            parsed = GeminiThreatResponse.model_validate_json(text)
        except (ValidationError, ValueError, TypeError, json.JSONDecodeError) as exc:
            logger.warning("Gemini returned malformed analysis JSON.")
            raise AnalysisError("AI analysis returned invalid structured data.") from exc

        indicators = [
            indicator.strip()
            for indicator in parsed.indicators
            if isinstance(indicator, str) and indicator.strip()
        ]

        recommendation = parsed.recommendation.strip()
        if not recommendation:
            recommendation = self._default_recommendation(parsed.threat_level)

        return ThreatAnalysis(
            threat_level=parsed.threat_level,
            confidence=parsed.confidence,
            summary=parsed.summary.strip(),
            meaning=parsed.meaning.strip(),
            reason=parsed.reason.strip(),
            indicators=indicators,
            recommendation=recommendation,
            model=self.model,
        )

    @staticmethod
    def _build_prompt(
        content: NormalizedContent,
        processing: ProcessedContent,
    ) -> str:
        return f"""
You are the contextual threat-analysis component of an authorized OSINT
monitoring system. Assess the supplied public-source content as an AI
assessment, not as a verified fact.

IMPORTANT:
- Analyze the whole content and its context.
- A keyword match establishes relevance, NOT threat.
- Distinguish ordinary discussion, reporting, criticism, historical or
  educational material from genuinely suspicious or threatening content.
- Use only evidence observable in the supplied content.
- Do not invent people, organizations, events, locations, intentions, or facts.
- Do not provide instructions that facilitate wrongdoing.
- Return ONLY the requested structured JSON.
- Do not expose chain-of-thought. The "reason" must be a concise evidence-based
  explanation, not private reasoning.

Content:
{content.content}

Cleaned content:
{processing.cleaned_content}

Detected language:
{processing.language or "unknown"}

Matched keywords:
{json.dumps(processing.matched_keywords, ensure_ascii=False)}

Assess:
1. contextual meaning and apparent intent
2. suspicious indicators, if any
3. threat/risk level: LOW, MEDIUM, HIGH, or CRITICAL
4. calibrated confidence from 0.0 to 1.0
5. concise factual summary
6. concise meaning explanation
7. concise evidence-based reason
8. practical recommendation

Indicators must be concrete and supported by the content. Possible indicator
categories include recruitment language, direct call to action, explicit threat,
violent intent, suspicious coordination, propaganda-like language, or targeted
threat. Do not include a category merely because a keyword appeared.

Recommendations should reflect the level:
LOW: routine monitoring recommended.
MEDIUM: review the content and surrounding context.
HIGH: prioritize human review.
CRITICAL: escalate for immediate human review according to organizational
procedures.
""".strip()

    @staticmethod
    def _default_recommendation(level: ThreatLevel) -> str:
        return {
            ThreatLevel.LOW: "Routine monitoring recommended.",
            ThreatLevel.MEDIUM: "Review the content and surrounding context.",
            ThreatLevel.HIGH: "Prioritize human review.",
            ThreatLevel.CRITICAL: (
                "Escalate for immediate human review according to organizational procedures."
            ),
        }[level]
