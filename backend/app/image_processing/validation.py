from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from PIL import Image, UnidentifiedImageError

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ALLOWED_PIL_FORMATS = {"JPEG", "PNG"}
FORMAT_TO_MIME = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
}

# Reasonable safeguard against zip-bomb / massive pixel allocations
Image.MAX_IMAGE_PIXELS = 40_000_000


class ImageValidationError(ValueError):
    """Raised when an uploaded file fails real image validation."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class ValidatedImageInfo:
    filename: str
    content_type: str
    pil_format: str
    file_size_bytes: int
    width_px: int
    height_px: int


def validate_image_upload(
    filename: str,
    raw_bytes: bytes,
    max_size_bytes: int,
) -> ValidatedImageInfo:
    """
    Validate an uploaded product label image:
      1. Extension allowlist (.jpg, .jpeg, .png)
      2. Non-empty & within max size limit
      3. Real magic-byte / structure verification using Pillow (rejects renamed .txt files)
    """
    safe_name = Path(filename or "").name or "unnamed"
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ImageValidationError(
            f'"{safe_name}" has an unsupported file extension. Only JPG, JPEG, and PNG images are allowed.',
            status_code=400,
        )

    size = len(raw_bytes)
    if size == 0:
        raise ImageValidationError(f'"{safe_name}" is empty.', status_code=400)

    if size > max_size_bytes:
        limit_mb = round(max_size_bytes / (1024 * 1024), 1)
        raise ImageValidationError(
            f'"{safe_name}" exceeds the maximum allowed size of {limit_mb} MB.',
            status_code=413,
        )

    try:
        with Image.open(BytesIO(raw_bytes)) as img:
            img.verify()
        # Re-open after verify() to read final format & dimensions cleanly
        with Image.open(BytesIO(raw_bytes)) as img:
            pil_format = (img.format or "").upper()
            width, height = img.size
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ImageValidationError(
            f'"{safe_name}" is not a valid or readable JPEG/PNG image.',
            status_code=400,
        ) from exc

    if pil_format not in ALLOWED_PIL_FORMATS:
        raise ImageValidationError(
            f'"{safe_name}" content format ({pil_format or "unknown"}) is not supported. Use JPEG or PNG.',
            status_code=400,
        )

    if width < 16 or height < 16:
        raise ImageValidationError(
            f'"{safe_name}" resolution ({width}x{height}px) is too small to inspect.',
            status_code=400,
        )

    return ValidatedImageInfo(
        filename=safe_name,
        content_type=FORMAT_TO_MIME[pil_format],
        pil_format=pil_format,
        file_size_bytes=size,
        width_px=width,
        height_px=height,
    )
