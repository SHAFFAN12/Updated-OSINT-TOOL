"""
Central dependency-injection wiring.

This is THE file another team member's real implementation gets plugged
into. Each get_* function below currently returns the Mock* implementation
when the corresponding USE_MOCK_* setting is true (which it is by
default). To integrate a real implementation:

  1. Implement the relevant interface in app/implementations/adapters/
     (e.g. GeminiKeywordProvider(KeywordProvider)).
  2. Import it below and return it from the corresponding get_* function
     when the mock flag is false.
  3. Set the USE_MOCK_* flag to false in your environment.

SearchService and all other services depend ONLY on the interfaces in
app/interfaces/ — never on concrete Mock*/Real* classes directly.
"""
from functools import lru_cache
from typing import Any

# Keep Motor optional for dependency wiring and static analysis. Repository
# constructors only require a database-like object at runtime.
AsyncIOMotorDatabase = Any

from app.core.config import Settings, get_settings
from app.database.mongodb import get_database
from app.database.repositories.analysis_repository import AnalysisRepository
from app.database.repositories.content_repository import ContentRepository
from app.database.repositories.search_repository import SearchRepository
from app.interfaces.analyzer import AIAnalyzer
from app.interfaces.collector import Collector
from app.interfaces.keyword_provider import KeywordProvider
from app.interfaces.processor import ContentProcessor
from app.implementations.mocks.analyzer import MockAIAnalyzer
from app.implementations.mocks.keyword import MockKeywordProvider
from app.implementations.mocks.processor import MockContentProcessor
from app.implementations.mocks.reddit import MockRedditCollector
from app.implementations.mocks.telegram import MockTelegramCollector
from app.implementations.mocks.web import MockWebCollector
from app.implementations.mocks.facebook import MockFacebookCollector


# ---------------------------------------------------------------------------
# Provider / Collector / Processor / Analyzer wiring
# ---------------------------------------------------------------------------

def get_keyword_provider(
    settings: Settings | None = None,
) -> KeywordProvider:
    settings = settings or get_settings()

    if settings.use_mock_keyword_service or not settings.gemini_api_key:
        return MockKeywordProvider()

    from app.implementations.adapters.gemini_keyword_provider import (
        GeminiKeywordProvider,
    )

    return GeminiKeywordProvider(
        api_key=settings.gemini_api_key,
        target_languages=settings.target_languages_list,
    )


def get_collectors(settings: Settings | None = None) -> list[Collector]:
    settings = settings or get_settings()
    collectors: list[Collector] = []

    if settings.use_mock_reddit:
        collectors.append(MockRedditCollector())
    else:
        if settings.reddit_client_id and settings.reddit_client_secret:
            from app.implementations.adapters.reddit import RedditCollector

            collectors.append(RedditCollector(
                client_id=settings.reddit_client_id,
                client_secret=settings.reddit_client_secret,
                user_agent=settings.reddit_user_agent,
            ))
        else:
            from app.implementations.adapters.reddit_scraper import RedditScraperCollector

            collectors.append(RedditScraperCollector(user_agent=settings.reddit_user_agent or None))

    if settings.use_mock_telegram:
        collectors.append(MockTelegramCollector())
    else:
        from app.implementations.adapters.telegram import TelegramCollector

        collectors.append(TelegramCollector())

    if settings.use_mock_web:
        collectors.append(MockWebCollector())
    else:
        from app.implementations.adapters.web import WebCollector

        collectors.append(
            WebCollector(
                provider=settings.web_search_provider,
                api_key=settings.web_search_api_key,
                google_cx=settings.web_search_google_cx,
            )
        )

    if settings.use_mock_facebook:
        collectors.append(MockFacebookCollector())
    else:
        from app.implementations.adapters.facebook import FacebookCollector

        collectors.append(FacebookCollector(access_token=settings.facebook_access_token))

    return collectors


def get_content_processor(settings: Settings | None = None) -> ContentProcessor:
    settings = settings or get_settings()
    if settings.use_mock_nlp:
        return MockContentProcessor()

    from app.implementations.adapters.nlp import RealContentProcessor

    return RealContentProcessor()


def get_ai_analyzer(settings: Settings | None = None) -> AIAnalyzer:
    settings = settings or get_settings()
    if settings.use_mock_ai or not settings.gemini_api_key:
        return MockAIAnalyzer()

    from app.implementations.adapters.ai_analysis import RealAIAnalyzer

    return RealAIAnalyzer(api_key=settings.gemini_api_key)


# ---------------------------------------------------------------------------
# Repositories
# ---------------------------------------------------------------------------

def get_search_repository(db: AsyncIOMotorDatabase | None = None) -> SearchRepository:
    return SearchRepository(db or get_database())


def get_content_repository(db: AsyncIOMotorDatabase | None = None) -> ContentRepository:
    return ContentRepository(db or get_database())


def get_analysis_repository(db: AsyncIOMotorDatabase | None = None) -> AnalysisRepository:
    return AnalysisRepository(db or get_database())


# ---------------------------------------------------------------------------
# Services
# ---------------------------------------------------------------------------

def get_search_service():
    # Imported lazily to avoid a circular import (search_service imports
    # nothing from dependencies, but keeping construction here in one place
    # avoids accidental cycles as the app grows).
    from app.services.search_service import SearchService

    settings = get_settings()
    return SearchService(
        settings=settings,
        keyword_provider=get_keyword_provider(settings),
        collectors=get_collectors(settings),
        processor=get_content_processor(settings),
        analyzer=get_ai_analyzer(settings),
        search_repo=get_search_repository(),
        content_repo=get_content_repository(),
        analysis_repo=get_analysis_repository(),
    )


def get_result_service():
    from app.services.result_service import ResultService

    return ResultService(
        search_repo=get_search_repository(),
        content_repo=get_content_repository(),
        analysis_repo=get_analysis_repository(),
    )


def get_keyword_service():
    from app.services.keyword_service import KeywordService

    settings = get_settings()
    return KeywordService(provider=get_keyword_provider(settings))
