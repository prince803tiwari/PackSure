import logging

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import health, inspections, reports, results
from app.core.config import get_settings
from app.database.database import Base, engine
from app.database import models as _models  # noqa: F401 — ensure metadata registration

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Backend API for PackSure — Product Label Compliance Inspection System. "
            "OCR and compliance modules are cleanly decoupled so PaddleOCR and OpenCV "
            "can be implemented independently."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Consistent string `detail` for FastAPI 422 errors (matches existing frontend api.js)
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_request: Request, exc: RequestValidationError):
        messages = []
        for err in exc.errors():
            loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
            msg = err.get("msg", "Invalid value")
            messages.append(f"{loc}: {msg}" if loc else msg)
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": "; ".join(messages) or "Request validation failed."},
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_request: Request, exc: HTTPException):
        detail = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
        return JSONResponse(status_code=exc.status_code, content={"detail": detail})

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception):
        logger.exception("Unhandled backend error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error occurred."},
        )

    # Ensure tables exist for local dev or explicitly allowed ephemeral SQLite.
    # For production PostgreSQL/Supabase, run `alembic upgrade head`.
    should_create_tables = (
        not settings.is_production
        or settings.allow_ephemeral_sqlite
    ) and settings.database_driver == "sqlite"
    if should_create_tables:
        try:
            Base.metadata.create_all(bind=engine)
        except Exception as exc:
            logger.warning("Skipping automatic create_all: %s", exc)

    @app.get("/", tags=["Health"])
    def root():
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "status": "ok",
            "health": f"{settings.api_v1_prefix}/health",
            "docs": "/docs",
        }

    app.include_router(health.router, prefix=settings.api_v1_prefix)
    app.include_router(inspections.router, prefix=settings.api_v1_prefix)
    app.include_router(results.router, prefix=settings.api_v1_prefix)
    app.include_router(reports.router, prefix=settings.api_v1_prefix)

    return app


app = create_app()
