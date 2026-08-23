# OSINT Threat Analysis Backend

**Member 1 deliverable — Backend + Integration.**

This is the central FastAPI controller for a multilingual OSINT / threat-analysis
system. It orchestrates keyword intelligence (Gemini/LLM), multi-source
collection (Reddit, Telegram, Web), content processing/NLP, and AI threat
analysis behind one clean API that the Next.js frontend talks to.

The frontend **never** calls Gemini, Reddit, Telegram, web search, or the AI
analysis model directly — it only calls this API.

```
USER → NEXT.JS FRONTEND → FASTAPI BACKEND (this repo) → Gemini/LLM → Reddit/Telegram/Web
     → Content Processing/NLP → AI Analysis Model → THREAT ANALYSIS REPORT → FASTAPI → FRONTEND
```

Runs **completely without any external API credentials** — every external
dependency is behind an interface with a working mock implementation, so the
whole pipeline (keyword expansion → collection → processing → analysis →
storage → retrieval) is fully testable today.

---

## 1. Project structure

```
backend/
├── app/
│   ├── main.py                     # FastAPI app, CORS, lifespan, error handlers
│   ├── dependencies.py             # DI wiring — swap mocks for real adapters here
│   │
│   ├── api/
│   │   ├── routes/
│   │   │   ├── health.py           # GET /health
│   │   │   ├── search.py           # POST /search, GET /search/{id}
│   │   │   ├── results.py          # GET /search/{id}/results, GET /results/{id}
│   │   │   └── analytics.py        # GET /analytics/overview
│   │   └── router.py               # aggregates all routers
│   │
│   ├── core/
│   │   ├── config.py                # env-based Settings (pydantic-settings)
│   │   ├── logging.py                # structured logging setup
│   │   └── exceptions.py             # AppError hierarchy → consistent API errors
│   │
│   ├── schemas/                     # Pydantic contracts (see section 6 below)
│   │   ├── keyword.py    ├── content.py   ├── processing.py
│   │   ├── analysis.py   ├── search.py    ├── results.py   └── errors.py
│   │
│   ├── interfaces/                  # Abstract contracts other members implement
│   │   ├── keyword_provider.py  (KeywordProvider)
│   │   ├── collector.py         (Collector)
│   │   ├── processor.py         (ContentProcessor)
│   │   └── analyzer.py          (AIAnalyzer)
│   │
│   ├── services/                    # Orchestration logic
│   │   ├── keyword_service.py   ├── collection_service.py
│   │   ├── processing_service.py├── analysis_service.py
│   │   ├── search_service.py        # <- the central pipeline orchestrator
│   │   └── result_service.py        # transforms DB docs -> clean API responses
│   │
│   ├── implementations/
│   │   ├── mocks/                   # Fully working mocks (default, mandatory)
│   │   │   ├── keyword.py  ├── reddit.py    ├── telegram.py
│   │   │   ├── web.py      ├── processor.py └── analyzer.py
│   │   └── adapters/                # (empty) — real implementations go here
│   │
│   └── database/
│       ├── mongodb.py               # Motor async client, connect/close/get
│       ├── indexes.py               # index creation
│       └── repositories/
│           ├── search_repository.py
│           ├── content_repository.py
│           └── analysis_repository.py
│
├── tests/
│   ├── unit/          # schemas, mocks, collection-service failure isolation
│   ├── integration/   # repositories + search_service against mongomock
│   └── e2e/           # full HTTP pipeline test (the "most important test")
│
├── .env.example
├── .gitignore
├── requirements.txt
├── pytest.ini
└── README.md
```

---

## 2. Architecture

**Modular monolith**, not microservices, as specified. Every external
dependency (Gemini, Reddit, Telegram, Web, NLP, AI analysis) sits behind an
abstract interface in `app/interfaces/`. `SearchService` — the central
orchestrator — depends **only** on those interfaces, never on concrete
`Mock*`/`Real*` classes. Concrete implementations are chosen in exactly one
place: `app/dependencies.py`, based on the `USE_MOCK_*` environment flags.

This means: to plug in a real implementation later, another team member (or
you) only needs to:

1. Implement the relevant interface in `app/implementations/adapters/`
   (e.g. `class GeminiKeywordProvider(KeywordProvider): ...`).
2. Register it in `app/dependencies.py`'s corresponding `get_*` function.
3. Flip the matching `USE_MOCK_*` flag to `false` in `.env`.

**`SearchService` is never touched.**

---

## 3. API endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Liveness + current mock-mode config |
| POST | `/api/v1/search` | Create a search session, kicks off the pipeline as a background task, returns immediately |
| GET | `/api/v1/search/{search_id}` | Poll search status/statistics |
| GET | `/api/v1/search/{search_id}/results` | Paginated, filterable analyzed results |
| GET | `/api/v1/results/{content_id}` | A single analyzed result |
| GET | `/api/v1/analytics/overview` | Aggregate stats across all searches |

Interactive docs: `/docs` (Swagger), `/redoc`, raw schema at `/openapi.json`.

---

## 4. How a keyword flows through the system

1. `POST /api/v1/search {"keyword": "weapons"}` → `SearchService.create_search()`
   creates a `search_sessions` document with status `pending` and returns a
   `search_id` immediately (202 Accepted). The full pipeline runs as a
   FastAPI `BackgroundTask` — the frontend is never blocked.
2. **STAGE 1 — Keyword Intelligence** (`keyword_expansion`): the original
   keyword is sent through the `KeywordProvider` interface. The mock
   (`MockKeywordProvider`) returns related terms plus translations for
   `sindhi`, `pashto`, `punjabi`, `saraiki` as a validated `KeywordExpansion`
   Pydantic model. A real `GeminiKeywordProvider` slots in here later without
   any other code changing.
3. **Collection** (`collecting`): all expanded keywords are sent to every
   registered `Collector` (`MockRedditCollector`, `MockTelegramCollector`,
   `MockWebCollector`) **concurrently** via `asyncio.gather`. Each collector's
   success/failure is tracked independently — one failing never drops the
   others' results. Every result, regardless of source, is normalized into
   the same `NormalizedContent` shape and stored in the `contents` collection.
4. **Processing / NLP** (`processing`): each `NormalizedContent` is run
   through the `ContentProcessor` interface (`MockContentProcessor` does
   keyword matching + relevance flagging). Output (`ProcessedContent`) is
   stored **alongside**, never over, the original content.
5. **STAGE 2 — AI Analysis** (`analyzing`): only content flagged
   `is_relevant=True` (and not a duplicate) is sent through the `AIAnalyzer`
   interface (`MockAIAnalyzer`) — this is the expensive stage, so irrelevant
   content is filtered out first. Output is a structured `ThreatAnalysis`
   (threat_level, confidence, summary, meaning, reason, indicators,
   recommendation) stored in the `analyses` collection, keyed to its
   `content_id`. **The AI assessment is never merged into or overwrites the
   source content** — `GET /results/{content_id}` always returns both,
   clearly separated.
6. Final status is computed from per-collector outcomes: `completed` if all
   collectors succeeded, `partial` if some failed but others returned data,
   `failed` if every collector failed (or keyword expansion itself failed).
7. Frontend polls `GET /search/{search_id}` until status is
   `completed`/`partial`/`failed`, then calls `GET /search/{search_id}/results`
   (paginated, filterable by `threat_level` / `source`) to render.

---

## 5. How each module plugs in

| Interface | File | Mock (works now) | Real implementation goes in | Owner |
|---|---|---|---|---|
| `KeywordProvider` | `interfaces/keyword_provider.py` | `MockKeywordProvider` | `implementations/adapters/gemini.py` → `GeminiKeywordProvider` | Gemini/LLM member |
| `Collector` (Reddit) | `interfaces/collector.py` | `MockRedditCollector` | `implementations/adapters/reddit.py` → `RedditCollector` | Reddit member |
| `Collector` (Telegram) | `interfaces/collector.py` | `MockTelegramCollector` | `implementations/adapters/telegram.py` → `TelegramCollector` | Telegram member |
| `Collector` (Web) | `interfaces/collector.py` | `MockWebCollector` | `implementations/adapters/web.py` → `WebCollector` | Web search member |
| `ContentProcessor` | `interfaces/processor.py` | `MockContentProcessor` | `implementations/adapters/nlp.py` → `RealContentProcessor` | NLP member |
| `AIAnalyzer` | `interfaces/analyzer.py` | `MockAIAnalyzer` | `implementations/adapters/ai_analysis.py` → `RealAIAnalyzer` | AI analysis member |

Each of them only needs to satisfy the `async def` method signature defined
in their interface file and raise the matching exception
(`KeywordServiceError`, `CollectorError`, `ProcessingError`, `AnalysisError`)
from `app/core/exceptions.py` on failure — nothing else in the backend needs
to change.

**MongoDB** (`app/database/`) stores three collections — `search_sessions`,
`contents`, `analyses` — exactly matching the schema in the original spec.
Repositories (`SearchRepository`, `ContentRepository`, `AnalysisRepository`)
are the only code that touches MongoDB directly; everything else works with
Pydantic models.

---

## 6. Core data contracts (Pydantic)

- `KeywordExpansion` — `original_keyword`, `related_terms`, `translations`
- `NormalizedContent` — `source`, `source_id`, `content`, `url` (required);
  `author`, `title`, `published_at` (optional)
- `ProcessedContent` — `is_relevant`, `language`, `cleaned_content`,
  `matched_keywords`, `duplicate`
- `ThreatAnalysis` — `threat_level` (LOW/MEDIUM/HIGH/CRITICAL), `confidence`
  (0–1), `summary`, `meaning`, `reason`, `indicators`, `recommendation`,
  `model`
- `SearchStatus` — `pending | keyword_expansion | collecting | processing |
  analyzing | completed | failed | partial`

---

## 7. Running the backend

### Prerequisites
- Python 3.11+
- A MongoDB instance (local `mongod`, Docker, or Atlas) — **only needed if
  you disable mock mode or want persistence to survive process restarts**;
  mock mode still requires MongoDB to be reachable, since results are
  written there (see note below on Mock Mode).

### Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # edit if needed — defaults work out of the box
```

### Run

```bash
uvicorn app.main:app --reload
```

Then visit:
- http://localhost:8000/docs (Swagger UI)
- http://localhost:8000/redoc
- http://localhost:8000/api/v1/health

### Run in mock mode (default, no external credentials needed)

All six `USE_MOCK_*` flags in `.env` default to `true`. In this mode the
pipeline runs entirely with `Mock*` implementations for Gemini, Reddit,
Telegram, Web, NLP, and AI analysis — **no API keys required at all**. The
only thing the backend still needs to reach is MongoDB, since it's the
system of record. If you don't have MongoDB running locally, the app will
still boot (it logs a warning instead of crashing), but any request that
touches the database will fail until MongoDB is reachable — point
`MONGODB_URI` in `.env` at any reachable MongoDB (local, Docker, or a free
Atlas cluster) to fully exercise the API by hand.

### Quick manual test

```bash
curl -X POST http://localhost:8000/api/v1/search \
  -H "Content-Type: application/json" \
  -d '{"keyword": "weapons"}'
# → {"search_id": "...", "keyword": "weapons", "status": "pending"}

curl http://localhost:8000/api/v1/search/<search_id>
curl http://localhost:8000/api/v1/search/<search_id>/results
curl http://localhost:8000/api/v1/analytics/overview
```

---

## 8. Running tests

Tests use `mongomock-motor` (an in-memory MongoDB-compatible mock), so
**the entire test suite runs with zero external dependencies** — no real
MongoDB, no real API credentials, nothing to install beyond
`requirements.txt`.

```bash
pip install -r requirements.txt
pytest
```

### Test results (last run in this environment)

```
31 passed in 0.35s
```

Coverage:
- **Unit** (`tests/unit/`) — schema validation, every mock implementation
  (keyword provider, 3 collectors, processor, analyzer, including
  determinism), and `CollectionService` partial-failure isolation.
- **Integration** (`tests/integration/`) — all three MongoDB repositories
  (create/read/update, original-content preservation, relevant-only
  filtering), and `SearchService.run_pipeline()` end-to-end against
  mongomock.
- **E2E** (`tests/e2e/`) — the full HTTP pipeline through the real FastAPI
  app: health, `/docs`/`/redoc`/`/openapi.json`, the complete
  `POST /search → poll status → GET results → GET single result → GET
  analytics` flow, 404 handling for unknown search/content IDs, validation
  errors, and pagination.

---

## 9. Error handling

All errors return a consistent envelope and never leak stack traces,
secrets, or credentials:

```json
{
  "success": false,
  "error": { "code": "COLLECTOR_ERROR", "message": "Reddit collection failed" }
}
```

`app/core/exceptions.py` defines the full hierarchy
(`KeywordServiceError`, `CollectorError`, `ProcessingError`,
`AnalysisError`, `DatabaseError`, `SearchNotFoundError`,
`ContentNotFoundError`). `app/main.py` registers handlers for `AppError`
and any unhandled exception; details are logged server-side only.

---

## 10. Security & scope notes

- No secrets are hard-coded anywhere; `.env` is git-ignored, `.env.example`
  lists every variable with empty defaults.
- This backend only orchestrates **public/authorized OSINT sources**. No
  private-group bypass, credential theft, or covert access logic exists or
  is intended to be added here.
- The frontend never receives Gemini/Reddit/Telegram/Web/NLP/AI internals —
  only the clean, normalized API responses defined in `schemas/results.py`.

---

## 11. What's intentionally NOT implemented here (belongs to other members)

- Real Gemini API integration (`GeminiKeywordProvider`)
- Real Reddit API integration (`RedditCollector`, e.g. via PRAW)
- Real Telegram integration (`TelegramCollector`, e.g. via Telethon)
- Real public web search integration (`WebCollector`)
- Real NLP pipeline (language detection, dedup, cleaning — `RealContentProcessor`)
- Real AI threat-analysis model/prompting (`RealAIAnalyzer`)
- The Next.js frontend itself

Each of the above only needs to implement its interface and be registered
in `app/dependencies.py` — the orchestration, API, database, error handling,
and tests already in this repo do not need to change.

---

## 12. Acceptance criteria status

All items from the original spec's acceptance checklist are met in mock
mode: FastAPI starts, `/docs`/`/redoc`/`/openapi.json` work, all 6 required
endpoints work, the full mock pipeline (keyword → 3 collectors → processing
→ analysis → MongoDB → results) runs and is covered by an automated e2e
test, partial collector failures are handled and surfaced as `partial`
status, errors are handled cleanly with no leaked internals, no secrets are
hard-coded, and mock mode works with zero external credentials. 31/31
automated tests pass.
