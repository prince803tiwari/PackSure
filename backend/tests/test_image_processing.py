from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from app.image_processing.preprocessing import run_preprocessing_pipeline
from app.image_processing.validation import ImageValidationError, validate_image_upload


def _make_image_bytes(fmt: str = "PNG", size: tuple[int, int] = (200, 120)) -> bytes:
    buf = BytesIO()
    img = Image.new("RGB", size, color=(240, 244, 248))
    img.save(buf, format=fmt)
    return buf.getvalue()


def test_validate_valid_jpeg_and_png():
    jpg_bytes = _make_image_bytes("JPEG", (320, 240))
    info = validate_image_upload("label.jpg", jpg_bytes, max_size_bytes=5 * 1024 * 1024)
    assert info.pil_format == "JPEG"
    assert info.content_type == "image/jpeg"
    assert (info.width_px, info.height_px) == (320, 240)

    png_bytes = _make_image_bytes("PNG", (180, 100))
    info2 = validate_image_upload("back.png", png_bytes, max_size_bytes=5 * 1024 * 1024)
    assert info2.pil_format == "PNG"
    assert info2.content_type == "image/png"


def test_rejects_renamed_text_file_with_jpg_extension():
    fake_bytes = b"not a real image at all"
    with pytest.raises(ImageValidationError) as exc:
        validate_image_upload("spoofed.jpg", fake_bytes, max_size_bytes=1024 * 1024)
    assert exc.value.status_code == 400


def test_rejects_unsupported_extension_and_oversized_file():
    png_bytes = _make_image_bytes("PNG")
    with pytest.raises(ImageValidationError):
        validate_image_upload("document.pdf", png_bytes, max_size_bytes=1024 * 1024)

    with pytest.raises(ImageValidationError) as exc:
        validate_image_upload("huge.png", png_bytes, max_size_bytes=10)
    assert exc.value.status_code == 413


def test_preprocessing_pipeline_preserves_original_and_marks_stubs_honestly(tmp_path: Path):
    src = tmp_path / "original.jpg"
    out = tmp_path / "preprocessed" / "out.png"
    src.write_bytes(_make_image_bytes("JPEG", (2400, 1200)))
    original_bytes = src.read_bytes()

    result = run_preprocessing_pipeline(src, out, max_dim=1000)

    assert src.read_bytes() == original_bytes  # Original evidence untouched
    assert out.exists()
    assert result.original_shape == (2400, 1200)
    assert result.output_shape == (1000, 500)

    stage_status = {s["stage"]: s["status"] for s in result.stages}
    assert stage_status["load"] == "completed"
    assert stage_status["resize"] == "completed"
    assert stage_status["save"] == "completed"
    # Honest stub flags — must NOT pretend unimplemented CV steps ran
    assert stage_status["rotation_correction"] == "not_implemented"
    assert stage_status["noise_reduction"] == "not_implemented"
    assert stage_status["contrast_enhancement"] == "not_implemented"
    assert stage_status["perspective_correction"] == "not_implemented"
