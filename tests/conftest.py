"""
Shared pytest fixtures.

Tests use mongomock-motor to simulate MongoDB in-memory, so the full test
suite runs with zero external dependencies (no real MongoDB, no real API
credentials) — matching the "mock mode is mandatory" requirement.
"""
import pytest
from httpx import AsyncClient, ASGITransport
from mongomock_motor import AsyncMongoMockClient

from app.core.config import get_settings
from app.database import mongodb as mongodb_module
from app.database.indexes import create_indexes
from app.database.repositories.analysis_repository import AnalysisRepository
from app.database.repositories.content_repository import ContentRepository
from app.database.repositories.search_repository import SearchRepository
from app.implementations.mocks.analyzer import MockAIAnalyzer
from app.implementations.mocks.keyword import MockKeywordProvider
from app.implementations.mocks.processor import MockContentProcessor
from app.implementations.mocks.reddit import MockRedditCollector
from app.implementations.mocks.telegram import MockTelegramCollector
from app.implementations.mocks.web import MockWebCollector
from app.services.result_service import ResultService
from app.services.search_service import SearchService


@pytest.fixture
async def mock_db():
    """A fresh in-memory MongoDB-compatible database for each test."""
    client = AsyncMongoMockClient()
    db = client["test_osint_db"]
    await create_indexes(db)
    yield db


@pytest.fixture
def search_repo(mock_db):
    return SearchRepository(mock_db)


@pytest.fixture
def content_repo(mock_db):
    return ContentRepository(mock_db)


@pytest.fixture
def analysis_repo(mock_db):
    return AnalysisRepository(mock_db)


@pytest.fixture
def search_service(search_repo, content_repo, analysis_repo):
    settings = get_settings()
    return SearchService(
        settings=settings,
        keyword_provider=MockKeywordProvider(),
        collectors=[MockRedditCollector(), MockTelegramCollector(), MockWebCollector()],
        processor=MockContentProcessor(),
        analyzer=MockAIAnalyzer(),
        search_repo=search_repo,
        content_repo=content_repo,
        analysis_repo=analysis_repo,
    )


@pytest.fixture
def result_service(search_repo, content_repo, analysis_repo):
    return ResultService(search_repo=search_repo, content_repo=content_repo, analysis_repo=analysis_repo)


@pytest.fixture
async def app_client(mock_db, monkeypatch):
    """
    An httpx AsyncClient wired against the real FastAPI app, but with the
    MongoDB connection replaced by the in-memory mock_db so tests never
    touch a real database.
    """
    mongodb_module.set_database(mock_db)

    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
