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
from app.database.models import GeneratedReport
from app.main import app
from app.services import inspection_service


def _png_bytes() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (320, 200), color=(235, 242, 250)).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture()
def report_client(tmp_path: Path, monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _fk(conn, _rec):
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(bind=engine)
    TestSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    settings = get_settings()
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path / "uploads"))
    monkeypatch.setattr(settings, "report_dir", str(tmp_path / "reports"))
    monkeypatch.setattr(settings, "ocr_engine", "mock")
    monkeypatch.setattr(inspection_service, "SessionLocal", TestSession)

    def _override():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override
    with TestClient(app) as tc:
        yield tc, TestSession, tmp_path / "reports"
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_pdf_report_generation_and_persistence(report_client):
    """[MOCK OCR TEST] Verifies real ReportLab PDF bytes, headers, and DB record."""
    client, Session, reports_dir = report_client

    up = client.post(
        "/api/v1/inspections/upload",
        files=[("images", ("pack.png", _png_bytes(), "image/png"))],
    )
    start = client.post(
        "/api/v1/inspections/start",
        json={
            "uploadId": up.json()["uploadId"],
            "productName": "Report Test Oats",
            "category": "Packaged Food & Beverages",
            "manufacturer": "Test Foods LLP",
            "description": "PDF test case",
        },
    )
    insp_id = start.json()["inspectionId"]

    res = client.get(f"/api/v1/inspections/{insp_id}/report")
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert f'{insp_id}-report.pdf' in res.headers["content-disposition"]
    assert res.content.startswith(b"%PDF-")
    assert len(res.content) > 1500
    assert (reports_dir / f"{insp_id}-report.pdf").exists()

    with Session() as db:
        rec = db.query(GeneratedReport).filter_by(inspection_id=insp_id).one()
        assert rec.is_mock is True
        assert rec.file_size_bytes == len(res.content)

    # Missing inspection -> 404
    assert client.get("/api/v1/inspections/PS-NOPE/report").status_code == 404
