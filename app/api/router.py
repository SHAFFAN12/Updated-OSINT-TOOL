from fastapi import APIRouter

from app.api.routes import analytics, auth, health, posts, results, search

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(search.router)
api_router.include_router(results.router)
api_router.include_router(analytics.router)
api_router.include_router(posts.router)
api_router.include_router(auth.router)
