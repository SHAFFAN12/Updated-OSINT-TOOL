"""
Production NLP/content-processing adapter.

The adapter is deliberately self-contained: it accepts NormalizedContent plus
an externally supplied keyword list and does not call collectors, databases,
Gemini, or the keyword-intelligence service.
"""
from __future__ import annotations

import html
import re
import unicodedata
from typing import Iterable, List

from app.core.exceptions import ProcessingError
from app.core.logging import get_logger
from app.interfaces.processor import ContentProcessor
from app.schemas.content import NormalizedContent
from app.schemas.processing import ProcessedContent

logger = get_logger(__name__)

_URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>()]+", re.IGNORECASE)
_MENTION_RE = re.compile(r"(?<!\w)@[A-Za-z0-9_][A-Za-z0-9_.-]*")
_WHITESPACE_RE = re.compile(r"\s+")
_REPEAT_RE = re.compile(r"([^\W_])\1{2,}", re.UNICODE)

# Unicode ranges useful for the requested scripts.
_RANGES = {
    "ur": ((0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF)),
    "sd": ((0x0700, 0x074F), (0x0800, 0x085F)),  # Arabic-script Sindhi signs
    "ps": ((0x0600, 0x06FF), (0x0750, 0x077F)),  # refined below by markers
    "pa": ((0x0A00, 0x0A7F),),
}

# Common script-specific letters/words make the heuristic more useful than
# Unicode ranges alone, especially because Urdu/Pashto/Sindhi share Arabic.
_SCRIPT_MARKERS = {
    "ur": set("ٹڈڑںھہےیچژگپڨڠے"),
    "sd": set("ڄڃڇڦڱڻڳڪکڻڌڀٺڊڏڍڎڐ"),
    "ps": set("ځڅډړږښګڼې"),
    "pa": set("ਅਆਇਈਉਊਏਐਓਔਕਖਗਘਙਚਛਜਝਞਟਠਡਢਣਤਥਦਧਨਪਫਬਭਮਯਰਲਵੜਸ਼ਸਹ"),
}

_LANGUAGE_WORDS = {
    "ur": {"ہے", "ہیں", "اور", "میں", "کے", "کی", "کا", "ہتھیار", "یہ"},
    "sd": {"سنڌي", "آهي", "آھن", "ٻولي", "۾", "سان", "جو"},
    "ps": {"دا", "د", "په", "کې", "سره", "دي", "وسلو"},
}

_ROMAN_URDU_WORDS = {
    "hai", "hain", "tha", "thi", "the", "aur", "ka", "ki", "ke", "ko",
    "se", "mein", "mai", "mujhe", "mujhy", "aap", "ap", "yeh", "yah",
    "woh", "wo", "kya", "kyun", "kyunke", "kar", "karo", "karen", "nahi",
    "nahin", "bilkul", "bohat", "bahut", "ek", "sab", "log", "ham", "hum",
    "un", "is", "us", "par", "pe", "me", "wala", "wali", "raha", "rahi",
}

def _has_codepoint(text: str, ranges: tuple[tuple[int, int], ...]) -> bool:
    return any(any(lo <= ord(ch) <= hi for lo, hi in ranges) for ch in text)

def _marker_count(text: str, markers: set[str]) -> int:
    return sum(ch in markers for ch in text)

def detect_language(text: str) -> str:
    """Best-effort, offline language identification for the supported set."""
    if not text or len(text.strip()) < 2:
        return "unknown"

    stripped = text.strip()
    scripts: list[str] = []

    latin_words = re.findall(r"[A-Za-z]+", stripped.lower())
    has_non_latin_script = bool(re.search(r"[\u0600-\u08FF\u0A00-\u0A7F]", stripped))
    if len(latin_words) >= 2 and has_non_latin_script:
        return "mixed"

    if _has_codepoint(stripped, _RANGES["pa"]):
        scripts.append("pa")

    marker_scores = {
        lang: _marker_count(stripped, markers)
        for lang, markers in _SCRIPT_MARKERS.items()
    }
    # Punjabi is unambiguous when Gurmukhi is present.
    if marker_scores["pa"] > 0:
        return "pa"

    arabic_candidates = ["ur", "sd", "ps"]
    tokens = set(re.findall(r"[\u0600-\u08FF]+", stripped))
    word_scores = {
        lang: len(tokens.intersection(words))
        for lang, words in _LANGUAGE_WORDS.items()
    }
    best = max(
        arabic_candidates,
        key=lambda x: (word_scores[x], marker_scores[x]),
    )
    best_score = marker_scores[best]
    if word_scores[best] > 0:
        tied = [
            x for x in arabic_candidates
            if word_scores[x] == word_scores[best]
            and marker_scores[x] == marker_scores[best]
        ]
        if len(tied) == 1:
            return best
    if best_score:
        # Shared Arabic letters can otherwise make Urdu dominate. Require a
        # modest marker signal before choosing a specific language.
        tied = [x for x in arabic_candidates if marker_scores[x] == best_score]
        if len(tied) == 1:
            return best

    latin_words = re.findall(r"[A-Za-z]+", stripped.lower())
    if latin_words:
        roman_hits = sum(word in _ROMAN_URDU_WORDS for word in latin_words)
        if roman_hits >= 2:
            return "roman-ur"

    # Plain Latin text is treated as English because English is the only
    # requested Latin-script language.
    if len(latin_words) >= 1:
        return "en"

    # Arabic-script text without enough language-specific evidence is
    # intentionally reported as unknown rather than guessed.
    if _has_codepoint(stripped, _RANGES["ur"]):
        return "unknown"
    return "unknown"

def clean_text(text: str) -> str:
    """Normalize text without destroying multilingual Unicode or hashtags."""
    if text is None:
        return ""

    value = unicodedata.normalize("NFKC", html.unescape(str(text)))
    # Remove markup tags while preserving their textual content.
    value = re.sub(r"<[^>]+>", " ", value)
    value = _URL_RE.sub(" ", value)
    value = _MENTION_RE.sub(" ", value)
    value = value.replace("\r\n", "\n").replace("\r", "\n")

    # Normalize Unicode punctuation variants while retaining meaningful
    # hashtag text and non-Latin scripts.
    punctuation_map = {
        "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
        "\u2013": "-", "\u2014": "-", "\u2212": "-",
        "\u2026": "...",
    }
    value = "".join(punctuation_map.get(ch, ch) for ch in value)

    # Collapse obvious accidental character flooding (e.g. coooool) while
    # keeping normal multilingual spelling intact.
    value = _REPEAT_RE.sub(r"\1\1", value)
    value = _WHITESPACE_RE.sub(" ", value).strip()
    return value

def _normalize_for_match(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    value = re.sub(r"\s+", " ", value).strip()
    return value

def _keyword_variants(keyword: str) -> list[str]:
    raw = keyword.strip()
    if not raw:
        return []
    variants = [raw]
    if raw.startswith("#"):
        variants.append(raw[1:])
    else:
        variants.append("#" + raw)
    return list(dict.fromkeys(v for v in variants if v))

def _contains_keyword(text: str, keyword: str) -> bool:
    """Unicode-aware exact/phrase/hashtag matching with normalized fallback."""
    target = _normalize_for_match(keyword)
    if not target:
        return False

    normalized_text = _normalize_for_match(text)
    for variant in _keyword_variants(target):
        candidate = _normalize_for_match(variant)
        if not candidate:
            continue

        # Hashtags are meaningful tokens; ordinary keywords use boundaries
        # so "arms" does not match "farms".
        if candidate.startswith("#"):
            if re.search(r"(?<![\w#])" + re.escape(candidate) + r"(?![\w])", normalized_text):
                return True
        elif " " in candidate:
            if re.search(r"(?<!\w)" + re.escape(candidate) + r"(?!\w)", normalized_text):
                return True
            # Also accept hashtag forms such as "arms control" -> "#armscontrol".
            compact = candidate.replace(" ", "")
            if re.search(r"(?<![\w#])#" + re.escape(compact) + r"(?!\w)", normalized_text):
                return True
        elif re.search(r"(?<!\w)" + re.escape(candidate) + r"(?!\w)", normalized_text):
            return True
    return False

class RealContentProcessor(ContentProcessor):
    """Independent, deterministic NLP adapter."""

    def __init__(self) -> None:
        self._seen_keys: set[str] = set()

    async def process(
        self, content: NormalizedContent, keywords: List[str]
    ) -> ProcessedContent:
        if not isinstance(content, NormalizedContent):
            raise ProcessingError("Content must be a NormalizedContent instance.")

        try:
            original = content.content or ""
            cleaned = clean_text(original)
            language = detect_language(cleaned)

            matched: list[str] = []
            seen: set[str] = set()
            for keyword in keywords or []:
                if not isinstance(keyword, str) or not keyword.strip():
                    continue
                value = keyword.strip()
                key = _normalize_for_match(value)
                if key not in seen and _contains_keyword(cleaned, value):
                    matched.append(value)
                    seen.add(key)

            dedupe_key = content.dedupe_key()
            duplicate = dedupe_key in self._seen_keys
            self._seen_keys.add(dedupe_key)

            return ProcessedContent(
                is_relevant=bool(matched),
                language=language,
                cleaned_content=cleaned,
                matched_keywords=matched,
                duplicate=duplicate,
            )
        except ProcessingError:
            raise
        except Exception as exc:
            logger.exception("NLP processing failed for content=%s", content.source_id)
            raise ProcessingError("Content processing failed.") from exc
