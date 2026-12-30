import os
from functools import lru_cache
from pathlib import Path
from typing import List, Optional
from urllib.parse import parse_qs, urlsplit

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parents[2]
IS_VERCEL = bool(os.environ.get("VERCEL"))

_DEFAULT_ENVIRONMENT = os.environ.get("VERCEL_ENV") or "development"
_DEFAULT_DB_URL = (
    "sqlite:////tmp/packsure.db"
    if IS_VERCEL
    else f"sqlite:///{(BACKEND_ROOT / 'packsure.db').as_posix()}"
)
_DEFAULT_UPLOAD_DIR = "/tmp/packsure_uploads" if IS_VERCEL else str(BACKEND_ROOT / "uploads")
_DEFAULT_REPORT_DIR = "/tmp/packsure_reports" if IS_VERCEL else str(BACKEND_ROOT / "generated_reports")
# Vercel Serverless Functions enforce a 4.5 MB request body limit
_DEFAULT_MAX_IMAGE_MB = 4 if IS_VERCEL else 8


def normalize_database_url(url: str) -> str:
    """
    Ensure PostgreSQL URIs from Supabase/Render/Railway work with SQLAlchemy + psycopg v3.
    - postgres://...   -> postgresql+psycopg://...
    - postgresql://... -> postgresql+psycopg://...
    """
    cleaned = (url or "").strip()
    if cleaned.startswith("postgres://"):
        return "postgresql+psycopg://" + cleaned[len("postgres://"):]
    if cleaned.startswith("postgresql://"):
        return "postgresql+psycopg://" + cleaned[len("postgresql://"):]
    return cleaned


def is_supabase_transaction_pooler(url: str) -> bool:
    """Return True when the URI targets a Supabase/Supavisor transaction pooler (port 6543)."""
    normalized = normalize_database_url(url)
    if not normalized.lower().startswith("postgresql"):
        return False
    parsed = urlsplit(normalized)
    host = (parsed.hostname or "").lower()
    port = parsed.port
    return port == 6543 and ("pooler.supabase.com" in host or "supabase" in host)


def build_sqlalchemy_connect_args(url: str) -> dict:
    """
    Build dialect-safe connect_args without mutating or logging credentials.
    - SQLite: check_same_thread=False for FastAPI threadpool / BackgroundTasks.
    - Supabase Transaction Pooler (port 6543): disable psycopg v3 prepared
      statements (`prepare_threshold=None`) to prevent DuplicatePreparedStatement.
    - Supabase hosts without explicit sslmode: enforce `sslmode='require'`.
    """
    normalized = normalize_database_url(url)
    lower = normalized.lower()
    if lower.startswith("sqlite"):
        return {"check_same_thread": False}

    connect_args: dict = {}
    if lower.startswith("postgresql"):
        parsed = urlsplit(normalized)
        host = (parsed.hostname or "").lower()
        query = {k.lower(): v for k, v in parse_qs(parsed.query).items()}

        if parsed.port == 6543:
            # Required for Supavisor / PgBouncer transaction pooling with psycopg v3
            connect_args["prepare_threshold"] = None

        if ("supabase.com" in host or "supabase.co" in host) and "sslmode" not in query:
            connect_args["sslmode"] = "require"

    return connect_args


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
    environment: str = _DEFAULT_ENVIRONMENT
    api_v1_prefix: str = "/api/v1"

    # Comma-separated allowed origins (no trailing slashes)
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Database (SQLite default for local dev; MUST set PostgreSQL/Supabase in production)
    database_url: str = _DEFAULT_DB_URL
    # Optional dedicated migration URI (e.g., Supabase Session Pooler port 5432 or direct connection)
    migration_database_url: Optional[str] = None
    allow_ephemeral_sqlite: bool = False

    # Private storage directories (use /tmp automatically on Vercel read-only FS)
    upload_dir: str = _DEFAULT_UPLOAD_DIR
    report_dir: str = _DEFAULT_REPORT_DIR
    max_image_size_mb: int = _DEFAULT_MAX_IMAGE_MB
    max_images_per_upload: int = 5

    # OCR engine selection: default "paddleocr" (never silently falls back to mock)
    ocr_engine: str = "paddleocr"

    # Optional bearer token hook (empty = disabled for local dev)
    api_auth_token: str = ""

    @property
    def is_production(self) -> bool:
        return self.environment.strip().lower() == "production"

    @property
    def normalized_database_url(self) -> str:
        return normalize_database_url(self.database_url)

    @property
    def effective_migration_database_url(self) -> str:
        return normalize_database_url(self.migration_database_url or self.database_url)

    @property
    def is_transaction_pooler(self) -> bool:
        return is_supabase_transaction_pooler(self.normalized_database_url)

    @property
    def database_driver(self) -> str:
        url = self.normalized_database_url.lower()
        if url.startswith("sqlite"):
            return "sqlite"
        if url.startswith("postgresql"):
            return "postgresql"
        return "other"

    @property
    def database_persistent(self) -> bool:
        if self.database_driver == "postgresql":
            return True
        return not (IS_VERCEL and self.database_driver == "sqlite")

    @property
    def database_warning(self) -> Optional[str]:
        if self.is_production and self.database_driver == "sqlite" and not self.allow_ephemeral_sqlite:
            return (
                "Production database is not configured. Set DATABASE_URL to a PostgreSQL "
                "or Supabase connection string instead of ephemeral SQLite."
            )
        if IS_VERCEL and self.database_driver == "sqlite":
            return "Using ephemeral /tmp SQLite on Vercel — data resets on cold starts."
        return None

    @property
    def cors_origin_list(self) -> List[str]:
        return [
            origin.strip().rstrip("/")
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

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
