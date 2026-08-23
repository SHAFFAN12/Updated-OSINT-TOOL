from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check():
    settings = get_settings()
    return {
        "status": "ok",
        "app": settings.app_name,
        "env": settings.app_env,
        "mock_mode": {
            "keyword_service": settings.use_mock_keyword_service,
            "reddit": settings.use_mock_reddit,
            "telegram": settings.use_mock_telegram,
            "web": settings.use_mock_web,
            "nlp": settings.use_mock_nlp,
            "ai": settings.use_mock_ai,
        },
    }
