from fastapi import APIRouter

from app.api.routes import analytics, health, results, search

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(search.router)
api_router.include_router(results.router)
api_router.include_router(analytics.router)
