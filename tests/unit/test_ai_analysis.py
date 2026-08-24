import json

import pytest

from app.core.exceptions import AnalysisError
from app.implementations.adapters.ai_analysis import RealAIAnalyzer
from app.schemas.analysis import ThreatLevel
from app.schemas.content import ContentSource, NormalizedContent
from app.schemas.processing import ProcessedContent


class FakeResponse:
    def __init__(self, text):
        self.text = text


class FakeModels:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

    async def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return FakeResponse(self.response)


class FakeAio:
    def __init__(self, models):
        self.models = models


class FakeClient:
    def __init__(self, response=None, error=None):
        models = FakeModels(response=response, error=error)
        self.aio = FakeAio(models)
        self.models = models


def _content(text="Weapons were discussed in parliament.", source_id="a1"):
    return NormalizedContent(
        source=ContentSource.WEB,
        source_id=source_id,
        content=text,
        url="https://example.com/a1",
    )


def _processing():
    return ProcessedContent(
        is_relevant=True,
        language="en",
        cleaned_content="Weapons were discussed in parliament.",
        matched_keywords=["weapons"],
    )


def _payload(level, confidence=0.75):
    return json.dumps({
        "threat_level": level,
        "confidence": confidence,
        "summary": "The content discusses weapons in a parliamentary context.",
        "meaning": "The content appears to be ordinary discussion.",
        "reason": "No explicit threat or violent call to action is present.",
        "indicators": [],
        "recommendation": "Routine monitoring recommended.",
    })


@pytest.mark.asyncio
@pytest.mark.parametrize("level", ["LOW", "MEDIUM", "HIGH", "CRITICAL"])
async def test_supported_threat_levels(level):
    analyzer = RealAIAnalyzer(client=FakeClient(response=_payload(level)))
    result = await analyzer.analyze(_content(), _processing())
    assert result.threat_level.value == level
    assert 0.0 <= result.confidence <= 1.0
    assert result.model == "gemini-3.6-flash"


@pytest.mark.asyncio
async def test_confidence_bounds_are_validated():
    analyzer = RealAIAnalyzer(client=FakeClient(response=_payload("HIGH", 1.5)))
    with pytest.raises(AnalysisError):
        await analyzer.analyze(_content(), _processing())


@pytest.mark.asyncio
async def test_malformed_json_raises_analysis_error():
    analyzer = RealAIAnalyzer(client=FakeClient(response="{not-json"))
    with pytest.raises(AnalysisError):
        await analyzer.analyze(_content(), _processing())


@pytest.mark.asyncio
async def test_missing_required_fields_raises_analysis_error():
    analyzer = RealAIAnalyzer(
        client=FakeClient(response=json.dumps({"threat_level": "LOW", "confidence": 0.5}))
    )
    with pytest.raises(AnalysisError):
        await analyzer.analyze(_content(), _processing())


@pytest.mark.asyncio
async def test_invalid_threat_level_raises_analysis_error():
    analyzer = RealAIAnalyzer(client=FakeClient(response=_payload("UNKNOWN")))
    with pytest.raises(AnalysisError):
        await analyzer.analyze(_content(), _processing())


@pytest.mark.asyncio
async def test_gemini_failure_is_wrapped():
    analyzer = RealAIAnalyzer(client=FakeClient(error=TimeoutError("timed out")))
    with pytest.raises(AnalysisError):
        await analyzer.analyze(_content(), _processing())


@pytest.mark.asyncio
async def test_empty_response_is_rejected():
    analyzer = RealAIAnalyzer(client=FakeClient(response=""))
    with pytest.raises(AnalysisError):
        await analyzer.analyze(_content(), _processing())


@pytest.mark.asyncio
async def test_non_relevant_content_is_not_sent_to_gemini():
    analyzer = RealAIAnalyzer(client=FakeClient(response=_payload("LOW")))
    processing = _processing().model_copy(update={"is_relevant": False})
    with pytest.raises(AnalysisError):
        await analyzer.analyze(_content(), processing)
    assert analyzer.client.models.calls == []


def test_real_analyzer_requires_api_key_without_injected_client():
    with pytest.raises(AnalysisError):
        RealAIAnalyzer(api_key="")
