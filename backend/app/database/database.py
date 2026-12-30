from collections.abc import Generator

from fastapi import HTTPException, status
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


def _build_engine():
    settings = get_settings()
    url = settings.normalized_database_url
    connect_args = {}
    engine_kwargs = {"future": True}

    if url.startswith("sqlite"):
        # Required for FastAPI threadpool / BackgroundTasks with SQLite
        connect_args["check_same_thread"] = False
    else:
        # Handle dropped idle connections cleanly on serverless / Supabase poolers
        engine_kwargs["pool_pre_ping"] = True

    eng = create_engine(url, connect_args=connect_args, **engine_kwargs)

    if url.startswith("sqlite"):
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
