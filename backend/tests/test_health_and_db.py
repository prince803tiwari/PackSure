from pathlib import Path

import pytest

from app.core.security import resolve_safe_path, sanitize_filename
from app.database.models import (
    ComplianceResult,
    ExtractedProductInformation,
    GeneratedReport,
    Inspection,
    InspectionStatus,
    OCRResult,
    RuleCheckStatus,
    UploadedImage,
)


def test_root_and_docs_endpoints(client):
    root_res = client.get("/")
    assert root_res.status_code == 200
    body = root_res.json()
    assert body["status"] == "ok"
    assert body["health"] == "/api/v1/health"
    assert body["docs"] == "/docs"

    docs_res = client.get("/docs")
    assert docs_res.status_code == 200
    assert "Swagger UI" in docs_res.text


def test_health_endpoint(client):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["ocrEngine"] == "paddleocr"
    assert body["isMockOcrEnabled"] is False


def test_cors_allows_vite_origin(client):
    res = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert res.status_code == 200
    assert res.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_sanitize_filename_and_path_traversal(tmp_path: Path):
    assert sanitize_filename("../../evil dir/photo (1).jpg") == "photo_1_.jpg"
    safe = resolve_safe_path(tmp_path, "sub/file.jpg")
    assert safe == (tmp_path / "sub" / "file.jpg").resolve()

    with pytest.raises(ValueError):
        resolve_safe_path(tmp_path, "../outside.jpg")


def test_all_six_orm_models_roundtrip_and_cascade(db_session):
    insp = Inspection(
        id="PS-TEST-0001",
        upload_id="UP-TEST-0001",
        product_name="Test Oats",
        category="Packaged Food & Beverages",
        manufacturer="Test Foods Pvt. Ltd.",
        description="Unit test fixture",
        status=InspectionStatus.PENDING_REVIEW.value,
        inspection_date="2026-12-30",
        is_mock=False,
    )
    db_session.add(insp)
    db_session.flush()

    img = UploadedImage(
        id="IMG-0001",
        upload_id="UP-TEST-0001",
        inspection_id=insp.id,
        original_filename="front.jpg",
        stored_filename="uuid-front.jpg",
        relative_path="UP-TEST-0001/uuid-front.jpg",
        content_type="image/jpeg",
        file_size_bytes=1024,
        width_px=800,
        height_px=600,
    )
    ocr = OCRResult(
        id="OCR-0001",
        inspection_id=insp.id,
        image_id=img.id,
        engine="paddleocr",
        is_mock=False,
        detected_text=[
            {
                "text": "MRP Rs. 150/-",
                "confidence": 0.97,
                "bounding_box": [[10, 20], [100, 20], [100, 50], [10, 50]],
            }
        ],
        average_confidence=0.97,
    )
    ext = ExtractedProductInformation(
        id="EXT-0001",
        inspection_id=insp.id,
        product_name="Test Oats",
        mrp="Rs. 150/-",
        is_mock=False,
    )
    comp = ComplianceResult(
        id="CMP-0001",
        inspection_id=insp.id,
        rule_id="LM-FONT-001",
        rule_name="Font Size Review",
        rule_ref="Rule 7 (Placeholder — Manual Review Only)",
        status=RuleCheckStatus.NEEDS_MANUAL_REVIEW.value,
        severity="medium",
        requires_manual_review=True,
        rule_verified=False,
        explanation="Physical scale calibration is required.",
        extracted_text="Pending calibration",
        evidence_ref="Image IMG-0001",
    )
    rep = GeneratedReport(
        id="REP-0001",
        inspection_id=insp.id,
        filename="PS-TEST-0001-report.pdf",
        relative_path="PS-TEST-0001-report.pdf",
        file_size_bytes=4096,
        is_mock=False,
    )
    db_session.add_all([img, ocr, ext, comp, rep])
    db_session.commit()

    loaded = db_session.get(Inspection, "PS-TEST-0001")
    assert loaded is not None
    assert len(loaded.images) == 1
    assert len(loaded.ocr_results) == 1
    assert loaded.extracted_info.mrp == "Rs. 150/-"
    assert len(loaded.compliance_results) == 1
    assert loaded.generated_report.filename == "PS-TEST-0001-report.pdf"

    # Verify cascade delete removes children cleanly
    db_session.delete(loaded)
    db_session.commit()
    assert db_session.get(UploadedImage, "IMG-0001") is None
    assert db_session.get(OCRResult, "OCR-0001") is None
    assert db_session.get(ExtractedProductInformation, "EXT-0001") is None
    assert db_session.get(ComplianceResult, "CMP-0001") is None
    assert db_session.get(GeneratedReport, "REP-0001") is None
