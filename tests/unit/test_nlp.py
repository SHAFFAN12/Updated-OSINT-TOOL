import json
from pathlib import Path

import pytest

from app.implementations.adapters.nlp import RealContentProcessor, clean_text, detect_language
from app.schemas.content import ContentSource, NormalizedContent


def _content(text: str, source_id: str = "x") -> NormalizedContent:
    return NormalizedContent(
        source=ContentSource.WEB,
        source_id=source_id,
        content=text,
        url="https://example.com/x",
    )


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("This is an English sentence.", "en"),
        ("یہ ایک اردو جملہ ہے۔", "ur"),
        ("هي سنڌي ٻوليءَ جو مثال آهي.", "sd"),
        ("دا د وسلو په اړه خبرې دي.", "ps"),
        ("ਇਹ ਪੰਜਾਬੀ ਭਾਸ਼ਾ ਦਾ ਉਦਾਹਰਨ ਹੈ।", "pa"),
        ("Yeh bohat aham khabar hai aur log baat kar rahe hain.", "roman-ur"),
        ("", "unknown"),
    ],
)
def test_language_detection(text, expected):
    assert detect_language(text) == expected


def test_cleaning_removes_html_urls_mentions_and_normalizes_whitespace():
    text = "<p>Hello&nbsp;&nbsp; @user </p>\n\nVisit https://example.com/a?q=1"
    cleaned = clean_text(text)
    assert cleaned == "Hello Visit"
    assert "@user" not in cleaned
    assert "https://" not in cleaned


def test_cleaning_preserves_multilingual_unicode_and_hashtags():
    text = "  ہتھیار #امن   سنڌي  "
    cleaned = clean_text(text)
    assert "ہتھیار" in cleaned
    assert "سنڌي" in cleaned
    assert "#امن" in cleaned


@pytest.mark.asyncio
async def test_keyword_matching_is_case_insensitive_exact_phrase_and_hashtag():
    processor = RealContentProcessor()
    result = await processor.process(
        _content("WEAPONS trafficking and #ArmsControl were discussed.", "k1"),
        ["weapons", "arms control"],
    )
    assert result.is_relevant is True
    assert result.matched_keywords == ["weapons", "arms control"]


@pytest.mark.asyncio
async def test_keyword_matching_does_not_match_inside_unrelated_words():
    processor = RealContentProcessor()
    result = await processor.process(_content("Farms are useful.", "k2"), ["arms"])
    assert result.is_relevant is False
    assert result.matched_keywords == []


@pytest.mark.asyncio
async def test_multilingual_keyword_matching():
    processor = RealContentProcessor()
    result = await processor.process(
        _content("یہ ہتھیار اور سنڌي #امن کا ذکر ہے۔", "k3"),
        ["ہتھیار", "سنڌي", "#امن"],
    )
    assert result.is_relevant is True
    assert result.matched_keywords == ["ہتھیار", "سنڌي", "#امن"]


@pytest.mark.asyncio
async def test_original_content_is_not_modified_and_duplicate_is_reported():
    processor = RealContentProcessor()
    original = "<b>Weapons</b>\nhttps://example.com"
    first = await processor.process(_content(original, "same"), ["weapons"])
    second = await processor.process(_content(original, "same"), ["weapons"])

    assert first.duplicate is False
    assert second.duplicate is True
    assert original == "<b>Weapons</b>\nhttps://example.com"
    assert first.cleaned_content == "Weapons"


@pytest.mark.asyncio
async def test_irrelevant_content_has_no_matches():
    processor = RealContentProcessor()
    result = await processor.process(
        _content("Parliament discussed agricultural policy.", "irrelevant"),
        ["weapons", "ہتھیار"],
    )
    assert result.is_relevant is False
    assert result.matched_keywords == []
