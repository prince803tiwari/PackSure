from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.security import require_optional_auth
from app.database.database import get_db
from app.database.models import Inspection
from app.schemas.inspection import InspectionResultsResponse
from app.services.inspection_service import serialize_results

router = APIRouter(prefix="/inspections", tags=["Results"])


@router.get(
    "/{inspection_id}/results",
    response_model=InspectionResultsResponse,
    dependencies=[Depends(require_optional_auth)],
)
def get_inspection_results(
    inspection_id: str,
    request: Request,
    db: Session = Depends(get_db),
):
    inspection = db.execute(
        select(Inspection)
        .options(
            joinedload(Inspection.images),
            joinedload(Inspection.ocr_results),
            joinedload(Inspection.extracted_info),
            joinedload(Inspection.compliance_results),
        )
        .where(Inspection.id == inspection_id)
    ).unique().scalar_one_or_none()

    if not inspection:
        raise HTTPException(
            status_code=404,
            detail=f"Inspection '{inspection_id}' was not found.",
        )

    base_url = str(request.base_url).rstrip("/")
    prefix = f"{base_url}{get_settings().api_v1_prefix}"
    return serialize_results(inspection, base_api_prefix=prefix)
