from fastapi import APIRouter

from app.core.config import IS_VERCEL, get_settings

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check():
    settings = get_settings()
    warning = settings.database_warning
    # Stay HTTP 200 so deployment monitors inspect details, while honestly reporting degraded state
    overall_status = (
        "degraded"
        if (settings.is_production and settings.database_driver == "sqlite" and not settings.allow_ephemeral_sqlite)
        else "ok"
    )
    payload = {
        "status": overall_status,
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "ocrEngine": settings.ocr_engine,
        "isMockOcrEnabled": settings.ocr_engine.strip().lower() == "mock",
        "databaseDriver": settings.database_driver,
        "databasePersistent": settings.database_persistent,
        "maxImageSizeMb": settings.max_image_size_mb,
        "maxImagesPerUpload": settings.max_images_per_upload,
        "ephemeralFileStorage": IS_VERCEL,
    }
    if warning:
        payload["databaseWarning"] = warning
    return payload
