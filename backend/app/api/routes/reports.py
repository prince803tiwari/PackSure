import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.security import require_optional_auth
from app.database.database import get_db
from app.database.models import GeneratedReport, Inspection
from app.reports.pdf_generator import generate_inspection_pdf
from app.utils.file_storage import save_report_bytes

router = APIRouter(prefix="/inspections", tags=["Reports"])


@router.get(
    "/{inspection_id}/report",
    dependencies=[Depends(require_optional_auth)],
)
def download_inspection_report(
    inspection_id: str,
    db: Session = Depends(get_db),
):
    """Generate (or regenerate) a ReportLab PDF compliance report and stream it back."""
    inspection = db.execute(
        select(Inspection)
        .options(
            joinedload(Inspection.images),
            joinedload(Inspection.ocr_results),
            joinedload(Inspection.extracted_info),
            joinedload(Inspection.compliance_results),
            joinedload(Inspection.generated_report),
        )
        .where(Inspection.id == inspection_id)
    ).unique().scalar_one_or_none()

    if not inspection:
        raise HTTPException(
            status_code=404,
            detail=f"Inspection '{inspection_id}' was not found.",
        )

    pdf_bytes = generate_inspection_pdf(inspection)
    filename = f"{inspection.id}-report.pdf"
    safe_name, _abs_path = save_report_bytes(filename, pdf_bytes)

    if inspection.generated_report:
        inspection.generated_report.filename = safe_name
        inspection.generated_report.relative_path = safe_name
        inspection.generated_report.file_size_bytes = len(pdf_bytes)
        inspection.generated_report.is_mock = bool(inspection.is_mock)
    else:
        db.add(
            GeneratedReport(
                id=f"REP-{uuid.uuid4().hex[:10].upper()}",
                inspection_id=inspection.id,
                filename=safe_name,
                relative_path=safe_name,
                file_size_bytes=len(pdf_bytes),
                is_mock=bool(inspection.is_mock),
            )
        )
    db.commit()

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{safe_name}"',
        },
    )
