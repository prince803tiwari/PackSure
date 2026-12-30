from pathlib import Path

import pytest

from app.compliance.validator import run_compliance_checks, summarize_inspection_status
from app.database.models import InspectionStatus, RuleCheckStatus
from app.extraction.product_extractor import extract_product_information
from app.ocr.engine_interface import OCREngineError
from app.ocr.mock_engine import MockOCREngine
from app.ocr.paddle_engine import PaddleOCREngine
from app.schemas.ocr import DetectedTextItem


def test_real_paddle_ocr_stub_raises_honestly():
    """Real PaddleOCR engine must NOT fabricate fake OCR output."""
    engine = PaddleOCREngine()
    assert engine.is_mock is False
    with pytest.raises(OCREngineError, match="not implemented"):
        engine.extract_text("PS-REAL-001", Path("sample.jpg"))


def test_mock_ocr_engine_explicitly_marks_is_mock():
    """[MOCK OCR TEST] Mock engine must always flag is_mock=True and engine='mock_ocr'."""
    engine = MockOCREngine()
    res = engine.extract_text("PS-MOCK-001", Path("sample.jpg"), image_id="IMG-1")
    assert res.is_mock is True
    assert res.engine == "mock_ocr"
    assert len(res.detected_text) > 0
    assert all(0.0 <= item.confidence <= 1.0 for item in res.detected_text)


def test_empty_ocr_yields_manual_review_not_violation():
    """Missing OCR text must NOT be treated as conclusive proof of absence on package."""
    extracted = extract_product_information([], fallback_product_name="Mystery Oats")
    assert extracted.mrp.status == "missing"

    results = run_compliance_checks(extracted, "Packaged Food & Beverages")
    by_id = {r.rule.rule_id: r for r in results}

    for rule_id in ("LM-MRP-001", "LM-QTY-001", "LM-MFG-001", "LM-CARE-001", "LM-OTH-001", "LM-FONT-001"):
        assert by_id[rule_id].evaluation.status == RuleCheckStatus.NEEDS_MANUAL_REVIEW
        assert by_id[rule_id].rule.rule_verified is False

    assert summarize_inspection_status(results) == InspectionStatus.PENDING_REVIEW


def test_controlled_flagged_rules_and_manual_font_review():
    """Controlled OCR fixture testing flagged MRP & non-standard unit + manual font size."""
    detections = [
        DetectedTextItem(text="Sample Turmeric Powder", confidence=0.95, bounding_box=[[0, 0], [100, 0], [100, 20], [0, 20]]),
        DetectedTextItem(text="MRP Rs. 92.00", confidence=0.96, bounding_box=[[0, 30], [100, 30], [100, 50], [0, 50]]),
        DetectedTextItem(text="Net Wt: 200 gms", confidence=0.95, bounding_box=[[0, 60], [100, 60], [100, 80], [0, 80]]),
        DetectedTextItem(text="Packed by: Agro Exports", confidence=0.92, bounding_box=[[0, 90], [100, 90], [100, 110], [0, 110]]),
        DetectedTextItem(text="Consumer Care: 1800-000-0100", confidence=0.93, bounding_box=[[0, 120], [100, 120], [100, 140], [0, 140]]),
    ]
    extracted = extract_product_information(detections)
    results = run_compliance_checks(extracted, "Spices & Dry Grocery")
    by_id = {r.rule.rule_id: r for r in results}

    assert by_id["LM-MRP-001"].evaluation.status == RuleCheckStatus.FLAGGED
    assert by_id["LM-QTY-001"].evaluation.status == RuleCheckStatus.FLAGGED
    assert by_id["LM-FONT-001"].evaluation.status == RuleCheckStatus.NEEDS_MANUAL_REVIEW
    assert summarize_inspection_status(results) == InspectionStatus.POTENTIAL_VIOLATION
