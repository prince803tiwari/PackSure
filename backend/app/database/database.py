from collections.abc import Generator

from fastapi import HTTPException, status
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import IS_VERCEL, build_sqlalchemy_connect_args, get_settings


class Base(DeclarativeBase):
    pass


def build_engine_kwargs(url: str, *, is_serverless: bool = IS_VERCEL) -> dict:
    """
    Determine safe SQLAlchemy engine options for SQLite, standard PostgreSQL,
    and Supabase Transaction Pooler (Supavisor port 6543).

    Uses NullPool when behind Supavisor transaction pooling or running on
    short-lived Vercel serverless functions so connection pooling is delegated
    to Supabase rather than duplicated inside each Python process.
    """
    kwargs: dict = {
        "future": True,
        "connect_args": build_sqlalchemy_connect_args(url),
    }

    if url.lower().startswith("sqlite"):
        return kwargs

    # Check port 6543 or serverless runtime for NullPool
    uses_null_pool = is_serverless or kwargs["connect_args"].get("prepare_threshold", "unset") is None
    if uses_null_pool:
        kwargs["poolclass"] = NullPool
    else:
        kwargs["pool_pre_ping"] = True

    return kwargs


def _build_engine():
    settings = get_settings()
    url = settings.normalized_database_url
    eng = create_engine(url, **build_engine_kwargs(url))

    if url.lower().startswith("sqlite"):
        @event.listens_for(eng, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return eng


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


def get_db() -> Generator[Session, None, None]:
    settings = get_settings()
    if settings.is_production and settings.database_driver == "sqlite" and not settings.allow_ephemeral_sqlite:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Production database is not configured. Set DATABASE_URL to a PostgreSQL "
                "or Supabase connection string before serving inspection data."
            ),
        )

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
