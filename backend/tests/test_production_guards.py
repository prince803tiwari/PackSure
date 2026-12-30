from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from sqlalchemy.pool import NullPool

from app.core.config import (
    Settings,
    build_sqlalchemy_connect_args,
    get_settings,
    is_supabase_transaction_pooler,
    normalize_database_url,
)
from app.database.database import build_engine_kwargs
from app.main import app


def test_normalize_database_url_for_supabase_and_postgres():
    assert (
        normalize_database_url("postgres://user:p%40ss%23word@aws-0-eu-central-1.pooler.supabase.com:6543/postgres")
        == "postgresql+psycopg://user:p%40ss%23word@aws-0-eu-central-1.pooler.supabase.com:6543/postgres"
    )
    assert (
        normalize_database_url("postgresql://user:pass@host:5432/postgres?sslmode=require")
        == "postgresql+psycopg://user:pass@host:5432/postgres?sslmode=require"
    )
    assert normalize_database_url("sqlite:///./packsure.db") == "sqlite:///./packsure.db"


def test_supabase_transaction_pooler_detection_and_connect_args():
    tx_url = "postgresql://demo_user:placeholder@aws-0-eu-central-1.pooler.supabase.com:6543/postgres"
    session_url = "postgresql://demo_user:placeholder@aws-0-eu-central-1.pooler.supabase.com:5432/postgres"
    explicit_ssl_url = f"{tx_url}?sslmode=verify-full"

    assert is_supabase_transaction_pooler(tx_url) is True
    assert is_supabase_transaction_pooler(session_url) is False

    tx_args = build_sqlalchemy_connect_args(tx_url)
    assert tx_args["prepare_threshold"] is None
    assert tx_args["sslmode"] == "require"

    explicit_args = build_sqlalchemy_connect_args(explicit_ssl_url)
    assert explicit_args["prepare_threshold"] is None
    assert "sslmode" not in explicit_args  # Let explicit URI query param win

    session_args = build_sqlalchemy_connect_args(session_url)
    assert "prepare_threshold" not in session_args
    assert session_args["sslmode"] == "require"

    tx_kwargs = build_engine_kwargs(normalize_database_url(tx_url), is_serverless=False)
    assert tx_kwargs["poolclass"] is NullPool

    serverless_session_kwargs = build_engine_kwargs(
        normalize_database_url(session_url), is_serverless=True
    )
    assert serverless_session_kwargs["poolclass"] is NullPool

    local_session_kwargs = build_engine_kwargs(
        normalize_database_url(session_url), is_serverless=False
    )
    assert "poolclass" not in local_session_kwargs
    assert local_session_kwargs["pool_pre_ping"] is True


def test_migration_database_url_override():
    s = Settings(
        _env_file=None,
        database_url="postgresql://demo_user:placeholder@aws-0-eu-central-1.pooler.supabase.com:6543/postgres",
        migration_database_url="postgresql://demo_user:placeholder@aws-0-eu-central-1.pooler.supabase.com:5432/postgres",
    )
    assert s.is_transaction_pooler is True
    assert ":5432/" in s.effective_migration_database_url
    assert s.effective_migration_database_url.startswith("postgresql+psycopg://")


def test_cors_origins_strip_trailing_slashes():
    s = Settings(
        _env_file=None,
        cors_origins="https://packsure.vercel.app/, http://localhost:5173/ ,",
    )
    assert s.cors_origin_list == ["https://packsure.vercel.app", "http://localhost:5173"]


def test_production_refuses_ephemeral_sqlite_and_reports_degraded_health(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(settings, "database_url", "sqlite:////tmp/packsure.db")
    monkeypatch.setattr(settings, "allow_ephemeral_sqlite", False)

    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        body = health.json()
        assert body["status"] == "degraded"
        assert body["environment"] == "production"
        assert body["databaseDriver"] == "sqlite"
        assert "databaseWarning" in body

        # Data endpoint MUST refuse to silently store production data in ephemeral SQLite
        insp = client.get("/api/v1/inspections")
        assert insp.status_code == 503
        assert "DATABASE_URL" in insp.json()["detail"]


def test_upload_enforces_configured_max_size_limit(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "max_image_size_mb", 1)

    # Create a >1MB uncompressed PNG via noisy RGB image
    import os
    raw_pixels = os.urandom(900 * 900 * 3)
    img = Image.frombytes("RGB", (900, 900), raw_pixels)
    buf = BytesIO()
    img.save(buf, format="PNG")
    payload = buf.getvalue()
    assert len(payload) > 1024 * 1024

    with TestClient(app) as client:
        res = client.post(
            "/api/v1/inspections/upload",
            files=[("images", ("large.png", payload, "image/png"))],
        )
        assert res.status_code == 413
        assert "exceeds" in res.json()["detail"].lower()
