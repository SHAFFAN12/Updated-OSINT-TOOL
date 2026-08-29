from fastapi import APIRouter, BackgroundTasks, Depends

from app.dependencies import get_keyword_service, get_result_service, get_search_service
from app.schemas.keyword import KeywordExpansion
from app.schemas.search import SearchCreateRequest, SearchCreateResponse, SearchStatusResponse
from app.services.keyword_service import KeywordService
from app.services.result_service import ResultService
from app.services.search_service import SearchService

router = APIRouter(tags=["search"])


@router.post("/keywords", response_model=KeywordExpansion)
@router.post("/keywords/expand", response_model=KeywordExpansion)
async def expand_keywords(
    payload: SearchCreateRequest,
    keyword_service: KeywordService = Depends(get_keyword_service),
):
    """
    Direct keyword expansion endpoint (Document 72.pdf spec).
    Expands a keyword into related terms and target regional languages.
    """
    return await keyword_service.expand(payload.keyword)


@router.post("/search", response_model=SearchCreateResponse, status_code=202)
async def create_search(
    payload: SearchCreateRequest,
    background_tasks: BackgroundTasks,
    search_service: SearchService = Depends(get_search_service),
):
    """
    Create a new search session and kick off the full pipeline
    (keyword expansion -> collection -> processing -> analysis) as a
    background task. Returns immediately with a search_id the frontend
    can poll (spec section 14 — asynchronous search).
    """
    session = await search_service.create_search(payload.keyword)
    background_tasks.add_task(search_service.run_pipeline, session["_id"])

    return SearchCreateResponse(
        search_id=session["_id"],
        keyword=session["original_keyword"],
        status=session["status"],
    )


@router.get("/search/{search_id}", response_model=SearchStatusResponse)
async def get_search_status(
    search_id: str,
    result_service: ResultService = Depends(get_result_service),
):
    return await result_service.get_search_status(search_id)
