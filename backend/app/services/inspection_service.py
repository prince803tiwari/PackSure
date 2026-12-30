import logging
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import desc, or_, select
from sqlalchemy.orm import Session, joinedload

from app.compliance.validator import run_compliance_checks, summarize_inspection_status
from app.core.config import get_settings
from app.core.security import resolve_safe_path
from app.database.database import SessionLocal
from app.database.models import (
    ComplianceResult,
    ExtractedProductInformation,
    Inspection,
    InspectionStatus,
    OCRResult,
    UploadedImage,
)
from app.extraction.product_extractor import extract_product_information
from app.image_processing.preprocessing import run_preprocessing_pipeline
from app.ocr.engine_interface import OCREngine, OCREngineError
from app.ocr.mock_engine import MockOCREngine
from app.ocr.paddle_engine import PaddleOCREngine
from app.ocr.text_detection import average_confidence, sort_detections_reading_order
from app.schemas.compliance import (
    ComplianceCheckResponse,
    INSPECTION_STATUS_TO_UI,
    RULE_STATUS_TO_UI,
)
from app.schemas.inspection import (
    ExtractedInfoResponse,
    InspectionResultsResponse,
    InspectionStatusResponse,
    InspectionSummaryResponse,
    StageStateSchema,
)
from app.schemas.ocr import DetectedTextItem, OCRResultSchema
from app.utils.file_storage import build_preprocessed_path

logger = logging.getLogger(__name__)

STAGE_ORDER = ("upload", "preprocess", "ocr", "rules", "report")


def get_ocr_engine() -> OCREngine:
    """
    Explicit engine selector — NEVER silently falls back from paddleocr to mock!
    Set OCR_ENGINE=mock in backend/.env ONLY for isolated API/frontend testing.
    """
    choice = get_settings().ocr_engine.strip().lower()
    if choice == "mock":
        return MockOCREngine()
    if choice == "paddleocr":
        return PaddleOCREngine()
    raise OCREngineError(f"Unsupported OCR_ENGINE value: '{choice}'. Use 'paddleocr' or 'mock'.")


def generate_inspection_id() -> str:
    year = datetime.now(timezone.utc).year
    suffix = uuid.uuid4().hex[:6].upper()
    return f"PS-{year}-{suffix}"


def _build_initial_stages() -> list[dict]:
    return [
        {"id": "upload", "state": "done", "message": "Uploaded image(s) validated and stored."},
        {"id": "preprocess", "state": "queued", "message": None},
        {"id": "ocr", "state": "queued", "message": None},
        {"id": "rules", "state": "queued", "message": None},
        {"id": "report", "state": "queued", "message": None},
    ]


def _update_stage(
    db: Session,
    inspection: Inspection,
    stage_id: str,
    state: str,
    message: Optional[str],
    progress_pct: int,
    status_value: Optional[str] = None,
) -> None:
    stages = list(inspection.stage_states or _build_initial_stages())
    updated = []
    for item in stages:
        if item["id"] == stage_id:
            updated.append({"id": stage_id, "state": state, "message": message})
        else:
            updated.append(item)
    inspection.stage_states = updated
    inspection.current_stage = stage_id
    inspection.progress_pct = progress_pct
    if status_value:
        inspection.status = status_value
    db.commit()


def create_inspection_record(
    db: Session,
    upload_id: str,
    product_name: str,
    category: str,
    manufacturer: str,
    description: str = "",
) -> Inspection:
    """Validate upload_id exists and create the queued Inspection DB record."""
    images = db.execute(
        select(UploadedImage).where(UploadedImage.upload_id == upload_id)
    ).scalars().all()
    if not images:
        raise LookupError(f"uploadId '{upload_id}' was not found or has no uploaded images.")

    existing = db.execute(
        select(Inspection).where(Inspection.upload_id == upload_id)
    ).scalar_one_or_none()
    if existing:
        raise ValueError(f"uploadId '{upload_id}' has already been started as '{existing.id}'.")

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    inspection = Inspection(
        id=generate_inspection_id(),
        upload_id=upload_id,
        product_name=product_name.strip(),
        category=category.strip(),
        manufacturer=manufacturer.strip(),
        description=(description or "").strip() or None,
        status=InspectionStatus.QUEUED.value,
        reviewer="Unassigned",
        current_stage="upload",
        progress_pct=15,
        stage_states=_build_initial_stages(),
        inspection_date=today,
        is_mock=get_settings().ocr_engine.strip().lower() == "mock",
        ocr_engine=get_settings().ocr_engine.strip().lower(),
    )
    db.add(inspection)
    for img in images:
        img.inspection_id = inspection.id
    db.commit()
    db.refresh(inspection)
    return inspection


def run_inspection_pipeline_job(
    inspection_id: str,
    session_factory=None,
) -> None:
    """
    Background worker running:
      1. Preprocessing (OpenCV load/resize + honest stubs)
      2. OCR engine (real PaddleOCR TODO stub OR explicit mock_ocr)
      3. Structured information extraction
      4. Configurable compliance rule evaluation
      5. Optional report generation hook (wired in Phase 5)
    """
    settings = get_settings()
    factory = session_factory or SessionLocal
    db = factory()
    try:
        inspection = db.execute(
            select(Inspection)
            .options(joinedload(Inspection.images))
            .where(Inspection.id == inspection_id)
        ).unique().scalar_one_or_none()
        if not inspection:
            logger.error("Background job could not find inspection %s", inspection_id)
            return

        # Stage: Preprocessing
        _update_stage(
            db, inspection, "preprocess", "active",
            "Running image loading/resizing pipeline...", 25,
            status_value=InspectionStatus.PROCESSING.value,
        )
        preprocessed_targets: list[tuple[UploadedImage, str]] = []
        for img in inspection.images:
            src_abs = resolve_safe_path(settings.upload_path, img.relative_path)
            prep_rel, prep_abs = build_preprocessed_path(img.upload_id, img.stored_filename)
            prep_result = run_preprocessing_pipeline(src_abs, prep_abs)
            img.preprocessed_relative_path = prep_rel
            img.preprocessing_metadata = {
                "original_shape": list(prep_result.original_shape),
                "output_shape": list(prep_result.output_shape),
                "stages": prep_result.stages,
            }
            preprocessed_targets.append((img, str(prep_abs)))
        db.commit()
        _update_stage(
            db, inspection, "preprocess", "done",
            "Images resized/saved (unimplemented CV enhancements flagged in metadata).", 40,
        )

        # Stage: OCR
        _update_stage(db, inspection, "ocr", "active", "Running configured OCR engine...", 50)
        engine = get_ocr_engine()
        inspection.ocr_engine = engine.engine_name
        inspection.is_mock = engine.is_mock

        all_detections: list[DetectedTextItem] = []
        for img, prep_abs_str in preprocessed_targets:
            ocr_out = engine.extract_text(
                inspection_id=inspection.id,
                image_path=resolve_safe_path(settings.upload_path, img.preprocessed_relative_path or img.relative_path),
                image_id=img.id,
            )
            ordered = sort_detections_reading_order(ocr_out.detected_text)
            avg_conf = ocr_out.average_confidence
            if avg_conf is None:
                avg_conf = average_confidence(ordered)

            db.add(
                OCRResult(
                    id=f"OCR-{uuid.uuid4().hex[:10].upper()}",
                    inspection_id=inspection.id,
                    image_id=img.id,
                    engine=ocr_out.engine,
                    is_mock=ocr_out.is_mock,
                    detected_text=[item.model_dump() for item in ordered],
                    average_confidence=avg_conf,
                    error_message=ocr_out.error_message,
                )
            )
            all_detections.extend(ordered)
        db.commit()
        _update_stage(
            db, inspection, "ocr", "done",
            f"{'[MOCK OCR] ' if engine.is_mock else ''}Extracted {len(all_detections)} text region(s).",
            70,
        )

        # Stage: Extraction + Compliance rules
        _update_stage(db, inspection, "rules", "active", "Extracting fields and evaluating draft rules...", 80)
        extracted = extract_product_information(
            all_detections,
            fallback_product_name=inspection.product_name,
        )
        ui_fields = extracted.to_ui_dict()
        db.add(
            ExtractedProductInformation(
                id=f"EXT-{uuid.uuid4().hex[:10].upper()}",
                inspection_id=inspection.id,
                product_name=ui_fields["productName"],
                manufacturer=ui_fields["manufacturer"],
                net_quantity=ui_fields["netQuantity"],
                mrp=ui_fields["mrp"],
                mfg_date=ui_fields["mfgDate"],
                consumer_care=ui_fields["consumerCare"],
                other_declarations=ui_fields["otherDeclarations"],
                field_metadata=extracted.to_metadata_dict(),
                is_mock=engine.is_mock,
            )
        )

        rule_results = run_compliance_checks(extracted, inspection.category)
        for rr in rule_results:
            db.add(
                ComplianceResult(
                    id=f"CMP-{uuid.uuid4().hex[:10].upper()}",
                    inspection_id=inspection.id,
                    rule_id=rr.rule.rule_id,
                    rule_name=rr.rule.name,
                    rule_ref=rr.rule.rule_ref,
                    status=rr.evaluation.status.value,
                    severity=rr.rule.severity,
                    requires_manual_review=rr.evaluation.requires_manual_review or rr.rule.requires_manual_review,
                    rule_verified=rr.rule.rule_verified,
                    explanation=rr.evaluation.explanation,
                    extracted_text=rr.evaluation.extracted_text,
                    evidence_ref=rr.evaluation.evidence_ref,
                    confidence=rr.evaluation.confidence,
                )
            )
        final_status = summarize_inspection_status(rule_results)
        db.commit()
        _update_stage(db, inspection, "rules", "done", f"Evaluated {len(rule_results)} rule check(s).", 90)

        # Stage: Report readiness (on-demand PDF generated in Phase 5 via /report endpoint)
        _update_stage(
            db, inspection, "report", "done",
            "Results saved. PDF report can be generated on demand.",
            100,
            status_value=final_status.value,
        )
    except OCREngineError as exc:
        logger.warning("OCR engine error on %s: %s", inspection_id, exc)
        inspection = db.get(Inspection, inspection_id)
        if inspection:
            inspection.error_message = str(exc)
            _update_stage(
                db, inspection, "ocr", "failed", str(exc), 50,
                status_value=InspectionStatus.FAILED.value,
            )
    except Exception as exc:
        logger.exception("Pipeline error on %s: %s", inspection_id, exc)
        inspection = db.get(Inspection, inspection_id)
        if inspection:
            inspection.error_message = str(exc)
            _update_stage(
                db, inspection, inspection.current_stage or "preprocess", "failed",
                "Pipeline failed; see server logs for details.", inspection.progress_pct,
                status_value=InspectionStatus.FAILED.value,
            )
    finally:
        db.close()


def serialize_summary(inspection: Inspection) -> InspectionSummaryResponse:
    return InspectionSummaryResponse(
        id=inspection.id,
        productName=inspection.product_name,
        category=inspection.category,
        manufacturer=inspection.manufacturer,
        description=inspection.description,
        date=inspection.inspection_date,
        status=INSPECTION_STATUS_TO_UI.get(inspection.status, "Pending Review"),
        reviewer=inspection.reviewer or "Unassigned",
        reportAvailable=inspection.status in (
            InspectionStatus.COMPLIANT.value,
            InspectionStatus.POTENTIAL_VIOLATION.value,
            InspectionStatus.PENDING_REVIEW.value,
        ) and bool(inspection.compliance_results),
        isDemo=bool(inspection.is_mock),
    )


def serialize_status(inspection: Inspection) -> InspectionStatusResponse:
    raw_stages = inspection.stage_states or _build_initial_stages()
    return InspectionStatusResponse(
        inspectionId=inspection.id,
        status=inspection.status,
        currentStage=inspection.current_stage,
        progressPct=inspection.progress_pct,
        stages=[StageStateSchema(**s) for s in raw_stages],
        error=inspection.error_message,
        isMock=bool(inspection.is_mock),
    )


def serialize_results(inspection: Inspection, base_api_prefix: str = "/api/v1") -> InspectionResultsResponse:
    summary = serialize_summary(inspection)
    ext = inspection.extracted_info
    extracted_payload = ExtractedInfoResponse(
        productName=ext.product_name if ext else None,
        manufacturer=ext.manufacturer if ext else None,
        netQuantity=ext.net_quantity if ext else None,
        mrp=ext.mrp if ext else None,
        mfgDate=ext.mfg_date if ext else None,
        consumerCare=ext.consumer_care if ext else None,
        otherDeclarations=ext.other_declarations if ext else None,
    )

    checks = [
        ComplianceCheckResponse(
            id=c.id,
            ruleId=c.rule_id,
            name=c.rule_name,
            ruleRef=c.rule_ref,
            status=RULE_STATUS_TO_UI.get(c.status, "Needs Manual Review"),
            rawStatus=c.status,
            severity=c.severity,
            requiresManualReview=c.requires_manual_review,
            ruleVerified=c.rule_verified,
            explanation=c.explanation,
            extractedText=c.extracted_text,
            evidenceRef=c.evidence_ref,
            confidence=c.confidence,
        )
        for c in inspection.compliance_results
    ]

    ocr_items = [
        OCRResultSchema(
            inspection_id=o.inspection_id,
            image_id=o.image_id,
            engine=o.engine,
            is_mock=o.is_mock,
            detected_text=[DetectedTextItem(**d) for d in (o.detected_text or [])],
            average_confidence=o.average_confidence,
            error_message=o.error_message,
        )
        for o in inspection.ocr_results
    ]
    confs = [o.average_confidence for o in inspection.ocr_results if o.average_confidence is not None]
    avg_conf = round(sum(confs) / len(confs), 4) if confs else None

    image_urls = [
        f"{base_api_prefix}/inspections/{inspection.id}/images/{img.id}"
        for img in inspection.images
    ]

    return InspectionResultsResponse(
        **summary.model_dump(),
        images=image_urls,
        extractedInfo=extracted_payload,
        complianceChecks=checks,
        ocrEngine=inspection.ocr_engine,
        isMock=bool(inspection.is_mock),
        ocrAverageConfidence=avg_conf,
        fieldMetadata=ext.field_metadata if ext else None,
        ocrResults=ocr_items,
    )


def list_inspections(
    db: Session,
    search: Optional[str] = None,
    status_filter: Optional[str] = None,
    date_filter: Optional[str] = None,
) -> list[InspectionSummaryResponse]:
    stmt = (
        select(Inspection)
        .options(joinedload(Inspection.compliance_results))
        .order_by(desc(Inspection.created_at))
    )

    if search and search.strip():
        like = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Inspection.id.ilike(like),
                Inspection.product_name.ilike(like),
                Inspection.manufacturer.ilike(like),
                Inspection.reviewer.ilike(like),
            )
        )

    if status_filter and status_filter != "All":
        # Accept either UI label ("Potential Violation") or canonical DB status
        reverse_map = {
            "Compliant": [InspectionStatus.COMPLIANT.value],
            "Potential Violation": [InspectionStatus.POTENTIAL_VIOLATION.value],
            "Pending Review": [
                InspectionStatus.PENDING_REVIEW.value,
                InspectionStatus.UPLOADED.value,
                InspectionStatus.QUEUED.value,
                InspectionStatus.PROCESSING.value,
                InspectionStatus.FAILED.value,
            ],
        }
        matched = reverse_map.get(status_filter, [status_filter])
        stmt = stmt.where(Inspection.status.in_(matched))

    if date_filter and date_filter.strip():
        stmt = stmt.where(Inspection.inspection_date == date_filter.strip())

    rows = db.execute(stmt).unique().scalars().all()
    return [serialize_summary(row) for row in rows]
