from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check():
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "ocrEngine": settings.ocr_engine,
        "isMockOcrEnabled": settings.ocr_engine.lower() == "mock",
        "databaseDriver": "sqlite" if settings.database_url.startswith("sqlite") else "postgresql",
    }
