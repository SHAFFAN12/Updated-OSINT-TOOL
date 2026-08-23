import pytest
from pydantic import ValidationError

from app.schemas.content import ContentSource, NormalizedContent
from app.schemas.keyword import KeywordExpansion
from app.schemas.analysis import ThreatAnalysis, ThreatLevel


def test_normalized_content_requires_core_fields():
    content = NormalizedContent(
        source=ContentSource.REDDIT,
        source_id="abc123",
        content="hello world",
        url="https://reddit.com/x",
    )
    assert content.author is None
    assert content.title is None
    assert content.dedupe_key() == "reddit:abc123"


def test_normalized_content_missing_required_field_raises():
    with pytest.raises(ValidationError):
        NormalizedContent(source=ContentSource.WEB, content="x", url="https://x.com")  # missing source_id


def test_keyword_expansion_all_keywords_dedupes():
    expansion = KeywordExpansion(
        original_keyword="weapons",
        related_terms=["weapons", "firearms"],
        translations={"sindhi": ["weapons_sd_1", "firearms"]},
    )
    all_kw = expansion.all_keywords()
    assert all_kw.count("firearms") == 1
    assert "weapons" in all_kw
    assert "weapons_sd_1" in all_kw


def test_threat_analysis_confidence_bounds():
    with pytest.raises(ValidationError):
        ThreatAnalysis(
            threat_level=ThreatLevel.HIGH,
            confidence=1.5,  # out of bounds
            summary="s",
            meaning="m",
            reason="r",
            recommendation="rec",
        )
