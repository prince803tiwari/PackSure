import uuid
from pathlib import Path

from app.core.config import get_settings
from app.core.security import resolve_safe_path, sanitize_filename

FORMAT_TO_EXT = {
    "JPEG": ".jpg",
    "PNG": ".png",
}


def generate_upload_id() -> str:
    return f"UP-{uuid.uuid4().hex[:12].upper()}"


def generate_image_id() -> str:
    return f"IMG-{uuid.uuid4().hex[:10].upper()}"


def save_original_image(upload_id: str, original_filename: str, pil_format: str, raw_bytes: bytes) -> dict:
    """
    Persist the unmodified original uploaded image under uploads/<upload_id>/
    using a server-generated UUID filename so evidence is never overwritten
    and user filenames can never trigger path traversal.
    """
    settings = get_settings()
    safe_original = sanitize_filename(original_filename, fallback="package_image")
    ext = FORMAT_TO_EXT.get(pil_format.upper(), ".jpg")
    stored_filename = f"{uuid.uuid4().hex}{ext}"
    relative_path = f"{sanitize_filename(upload_id)}/{stored_filename}"

    target_path = resolve_safe_path(settings.upload_path, relative_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_bytes(raw_bytes)

    return {
        "original_filename": safe_original,
        "stored_filename": stored_filename,
        "relative_path": relative_path,
        "absolute_path": target_path,
    }


def build_preprocessed_path(upload_id: str, stored_filename: str) -> tuple[str, Path]:
    """Return (relative_path, absolute_path) for storing a preprocessed copy alongside original evidence."""
    settings = get_settings()
    stem = Path(stored_filename).stem
    prep_filename = f"{stem}_preprocessed.png"
    relative_path = f"{sanitize_filename(upload_id)}/preprocessed/{prep_filename}"
    abs_path = resolve_safe_path(settings.upload_path, relative_path)
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    return relative_path, abs_path


def save_report_bytes(filename: str, pdf_bytes: bytes) -> tuple[str, Path]:
    """Store a generated PDF strictly inside REPORT_DIR."""
    settings = get_settings()
    safe_name = sanitize_filename(filename, fallback="inspection-report.pdf")
    if not safe_name.lower().endswith(".pdf"):
        safe_name = f"{safe_name}.pdf"
    abs_path = resolve_safe_path(settings.report_path, safe_name)
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    abs_path.write_bytes(pdf_bytes)
    return safe_name, abs_path
