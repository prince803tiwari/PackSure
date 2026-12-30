import os
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parents[2]
IS_VERCEL = bool(os.environ.get("VERCEL"))

_DEFAULT_DB_URL = (
    "sqlite:////tmp/packsure.db"
    if IS_VERCEL
    else f"sqlite:///{(BACKEND_ROOT / 'packsure.db').as_posix()}"
)
_DEFAULT_UPLOAD_DIR = "/tmp/packsure_uploads" if IS_VERCEL else str(BACKEND_ROOT / "uploads")
_DEFAULT_REPORT_DIR = "/tmp/packsure_reports" if IS_VERCEL else str(BACKEND_ROOT / "generated_reports")


class Settings(BaseSettings):
    """Environment-driven application settings."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "PackSure Backend API"
    app_version: str = "0.1.0"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"

    # Comma-separated allowed origins
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Database (SQLite default; swap to PostgreSQL/Supabase via DATABASE_URL)
    database_url: str = _DEFAULT_DB_URL

    # Private storage directories (use /tmp automatically on Vercel read-only FS)
    upload_dir: str = _DEFAULT_UPLOAD_DIR
    report_dir: str = _DEFAULT_REPORT_DIR
    max_image_size_mb: int = 8
    max_images_per_upload: int = 5

    # OCR engine selection: default "paddleocr" (never silently falls back to mock)
    ocr_engine: str = "paddleocr"

    # Optional bearer token hook (empty = disabled for local dev)
    api_auth_token: str = ""

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def upload_path(self) -> Path:
        path = Path(self.upload_dir)
        if not path.is_absolute():
            path = (BACKEND_ROOT / path).resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def report_path(self) -> Path:
        path = Path(self.report_dir)
        if not path.is_absolute():
            path = (BACKEND_ROOT / path).resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def max_image_size_bytes(self) -> int:
        return self.max_image_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
