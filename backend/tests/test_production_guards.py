from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from app.core.config import Settings, get_settings, normalize_database_url
from app.main import app


def test_normalize_database_url_for_supabase_and_postgres():
    assert (
        normalize_database_url("postgres://user:pass@host:5432/postgres")
        == "postgresql+psycopg://user:pass@host:5432/postgres"
    )
    assert (
        normalize_database_url("postgresql://user:pass@host:5432/postgres?sslmode=require")
        == "postgresql+psycopg://user:pass@host:5432/postgres?sslmode=require"
    )
    assert normalize_database_url("sqlite:///./packsure.db") == "sqlite:///./packsure.db"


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
