from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import require_optional_auth, resolve_safe_path
from app.database.database import get_db
from app.database.models import Inspection, UploadedImage
from app.image_processing.validation import ImageValidationError, validate_image_upload
from app.schemas.inspection import (
    InspectionStatusResponse,
    InspectionSummaryResponse,
    StartInspectionRequest,
    StartInspectionResponse,
    UploadImageResponse,
)
from app.services.inspection_service import (
    create_inspection_record,
    list_inspections,
    run_inspection_pipeline_job,
    serialize_status,
)
from app.utils.file_storage import generate_image_id, generate_upload_id, save_original_image

router = APIRouter(prefix="/inspections", tags=["Inspections"])


@router.post(
    "/upload",
    response_model=UploadImageResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_optional_auth)],
)
async def upload_inspection_images(
    images: list[UploadFile] = File(...),
    productName: Optional[str] = Form(default=None),  # noqa: N803 — matches frontend contract
    category: Optional[str] = Form(default=None),
    manufacturer: Optional[str] = Form(default=None),
    description: Optional[str] = Form(default=None),
    db: Session = Depends(get_db),
):
    """Accept and validate 1–5 product packaging images (`images` multipart field)."""
    settings = get_settings()
    if not images:
        raise HTTPException(status_code=400, detail="Please upload at least one image file.")

    if len(images) > settings.max_images_per_upload:
        raise HTTPException(
            status_code=400,
            detail=f"Maximum {settings.max_images_per_upload} images allowed per inspection.",
        )

    # Validate every image completely before persisting any file
    validated_payloads = []
    for file in images:
        raw = await file.read()
        try:
            info = validate_image_upload(
                filename=file.filename or "package_image",
                raw_bytes=raw,
                max_size_bytes=settings.max_image_size_bytes,
            )
        except ImageValidationError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
        validated_payloads.append((info, raw))

    upload_id = generate_upload_id()
    uploaded_names: list[str] = []

    for info, raw in validated_payloads:
        saved = save_original_image(upload_id, info.filename, info.pil_format, raw)
        db.add(
            UploadedImage(
                id=generate_image_id(),
                upload_id=upload_id,
                original_filename=saved["original_filename"],
                stored_filename=saved["stored_filename"],
                relative_path=saved["relative_path"],
                content_type=info.content_type,
                file_size_bytes=info.file_size_bytes,
                width_px=info.width_px,
                height_px=info.height_px,
            )
        )
        uploaded_names.append(saved["original_filename"])

    db.commit()
    return UploadImageResponse(uploadId=upload_id, uploadedFiles=uploaded_names)


@router.post(
    "/start",
    response_model=StartInspectionResponse,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(require_optional_auth)],
)
def start_inspection(
    payload: StartInspectionRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Create the Inspection record and queue the preprocessing -> OCR -> rules background job."""
    try:
        inspection = create_inspection_record(
            db=db,
            upload_id=payload.uploadId,
            product_name=payload.productName,
            category=payload.category,
            manufacturer=payload.manufacturer,
            description=payload.description or "",
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    background_tasks.add_task(run_inspection_pipeline_job, inspection.id)

    return StartInspectionResponse(
        inspectionId=inspection.id,
        status=inspection.status,
        isMock=bool(inspection.is_mock),
    )


@router.get(
    "",
    response_model=list[InspectionSummaryResponse],
    dependencies=[Depends(require_optional_auth)],
)
def get_inspection_history(
    search: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    date: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Return a flat JSON array matching existing frontend InspectionHistory/Dashboard/Reports."""
    return list_inspections(db, search=search, status_filter=status_filter, date_filter=date)


@router.get(
    "/{inspection_id}/status",
    response_model=InspectionStatusResponse,
    dependencies=[Depends(require_optional_auth)],
)
def get_inspection_status(
    inspection_id: str,
    db: Session = Depends(get_db),
):
    inspection = db.get(Inspection, inspection_id)
    if not inspection:
        raise HTTPException(status_code=404, detail=f"Inspection '{inspection_id}' was not found.")
    return serialize_status(inspection)


@router.get(
    "/{inspection_id}/images/{image_id}",
    dependencies=[Depends(require_optional_auth)],
)
def get_inspection_image(
    inspection_id: str,
    image_id: str,
    db: Session = Depends(get_db),
):
    """
    Serve an inspection's original evidence image safely:
      - Verifies image belongs to inspection_id
      - Prevents path traversal outside UPLOAD_DIR
      - Respects optional auth hook (`require_optional_auth`)
    """
    image = db.execute(
        select(UploadedImage).where(
            UploadedImage.id == image_id,
            UploadedImage.inspection_id == inspection_id,
        )
    ).scalar_one_or_none()
    if not image:
        raise HTTPException(status_code=404, detail="Inspection image not found.")

    try:
        file_path = resolve_safe_path(get_settings().upload_path, image.relative_path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid stored image path.") from exc

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Stored image file is missing on disk.")

    return FileResponse(path=file_path, media_type=image.content_type)
