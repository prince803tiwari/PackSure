from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.database.database import Base, get_db
from app.main import app
from app.services import inspection_service


def _png_bytes(size=(240, 160), color=(255, 255, 255)) -> bytes:
    buf = BytesIO()
    Image.new("RGB", size, color=color).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture()
def isolated_env(tmp_path: Path, monkeypatch):
    """Isolated SQLite DB + temp upload/report dirs per integration test."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _fk(dbapi_connection, _record):
        cur = dbapi_connection.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(bind=engine)
    TestSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    settings = get_settings()
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path / "uploads"))
    monkeypatch.setattr(settings, "report_dir", str(tmp_path / "reports"))
    monkeypatch.setattr(settings, "ocr_engine", "mock")
    monkeypatch.setattr(inspection_service, "SessionLocal", TestSessionLocal)

    def _override_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    with TestClient(app) as test_client:
        yield test_client, settings
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_upload_validation_errors(isolated_env):
    client, _ = isolated_env

    # Missing images field -> clean string 422 detail (not Pydantic list)
    res_missing = client.post("/api/v1/inspections/upload", data={"productName": "Test"})
    assert res_missing.status_code == 422
    assert isinstance(res_missing.json()["detail"], str)

    # Spoofed text bytes claiming to be .jpg -> 400
    res_fake = client.post(
        "/api/v1/inspections/upload",
        files=[("images", ("fake.jpg", b"plain text not image", "image/jpeg"))],
    )
    assert res_fake.status_code == 400
    assert "not a valid" in res_fake.json()["detail"].lower()

    # Unknown uploadId on start -> 404
    res_404 = client.post(
        "/api/v1/inspections/start",
        json={
            "uploadId": "UP-DOES-NOT-EXIST",
            "productName": "Sample Oats",
            "category": "Packaged Food & Beverages",
            "manufacturer": "Sample Corp",
        },
    )
    assert res_404.status_code == 404


def test_end_to_end_workflow_with_mock_ocr(isolated_env):
    """[MOCK OCR INTEGRATION TEST] Verifies full upload -> start -> status -> results -> history -> image route."""
    client, settings = isolated_env
    assert settings.ocr_engine == "mock"

    # 1. Upload two valid images using exact frontend field name "images"
    up_res = client.post(
        "/api/v1/inspections/upload",
        files=[
            ("images", ("front.png", _png_bytes(), "image/png")),
            ("images", ("back.png", _png_bytes(color=(230, 240, 250)), "image/png")),
        ],
        data={"productName": "Sunrise Oats", "category": "Packaged Food & Beverages"},
    )
    assert up_res.status_code == 201
    upload_data = up_res.json()
    assert upload_data["uploadId"].startswith("UP-")
    assert len(upload_data["uploadedFiles"]) == 2

    # 2. Start inspection (TestClient runs BackgroundTasks synchronously before returning)
    start_res = client.post(
        "/api/v1/inspections/start",
        json={
            "uploadId": upload_data["uploadId"],
            "productName": "Sunrise Oats 500g",
            "category": "Packaged Food & Beverages",
            "manufacturer": "Sample Foods Pvt. Ltd.",
            "description": "Integration test pouch",
        },
    )
    assert start_res.status_code == 202
    inspection_id = start_res.json()["inspectionId"]
    assert start_res.json()["isMock"] is True

    # 3. Check status endpoint
    st_res = client.get(f"/api/v1/inspections/{inspection_id}/status")
    assert st_res.status_code == 200
    st = st_res.json()
    assert st["progressPct"] == 100
    assert st["isMock"] is True
    assert all(stage["state"] == "done" for stage in st["stages"])

    # 4. Check results endpoint
    res = client.get(f"/api/v1/inspections/{inspection_id}/results")
    assert res.status_code == 200
    body = res.json()
    assert body["id"] == inspection_id
    assert body["isMock"] is True
    assert body["ocrEngine"] == "mock_ocr"
    assert len(body["images"]) == 2
    assert len(body["complianceChecks"]) == 6
    assert body["extractedInfo"]["mrp"] is not None

    font_check = next(c for c in body["complianceChecks"] if c["ruleId"] == "LM-FONT-001")
    assert font_check["rawStatus"] == "NEEDS_MANUAL_REVIEW"
    assert font_check["status"] == "Needs Manual Review"

    # 5. Fetch served image safely through inspection route
    img_url = body["images"][0].replace("http://testserver", "")
    img_res = client.get(img_url)
    assert img_res.status_code == 200
    assert img_res.headers["content-type"] == "image/png"

    # 6. Check history list & filters (flat array)
    hist_all = client.get("/api/v1/inspections")
    assert hist_all.status_code == 200
    assert isinstance(hist_all.json(), list)
    assert len(hist_all.json()) == 1

    hist_match = client.get("/api/v1/inspections?search=Sunrise")
    assert len(hist_match.json()) == 1

    hist_miss = client.get("/api/v1/inspections?search=NonExistentProduct")
    assert len(hist_miss.json()) == 0


def test_default_paddle_ocr_fails_honestly_without_faking_results(isolated_env, monkeypatch):
    """[REAL OCR STUB TEST] When OCR_ENGINE=paddleocr, pipeline must fail clearly rather than fake data."""
    client, settings = isolated_env
    monkeypatch.setattr(settings, "ocr_engine", "paddleocr")

    up_res = client.post(
        "/api/v1/inspections/upload",
        files=[("images", ("front.png", _png_bytes(), "image/png"))],
    )
    upload_id = up_res.json()["uploadId"]

    start_res = client.post(
        "/api/v1/inspections/start",
        json={
            "uploadId": upload_id,
            "productName": "Real Engine Check",
            "category": "Packaged Food & Beverages",
            "manufacturer": "Real Foods",
        },
    )
    inspection_id = start_res.json()["inspectionId"]

    st = client.get(f"/api/v1/inspections/{inspection_id}/status").json()
    assert st["status"] == "FAILED"
    assert st["isMock"] is False
    assert "not implemented" in (st["error"] or "").lower()
