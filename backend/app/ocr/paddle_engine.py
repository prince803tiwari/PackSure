"""
PaddleOCR Engine Interface Placeholder (USER-OWNED MODULE)
----------------------------------------------------------
This module is intentionally left as a clean TODO stub so you can implement
and understand your own PaddleOCR integration without fabricated OCR results.

When ready to implement:
  1. Install PaddlePaddle + PaddleOCR inside backend/.venv (Python 3.12):
       pip install paddlepaddle==2.6.2 paddleocr==2.9.1
  2. Initialize `PaddleOCR(use_angle_cls=True, lang='en')` lazily inside __init__.
  3. Run `self._ocr.ocr(str(image_path), cls=True)` inside `extract_text()`.
  4. Map each detected box into `DetectedTextItem(text=..., confidence=..., bounding_box=...)`.
  5. Keep `is_mock = False` and compute `average_confidence`.
"""

from pathlib import Path
from typing import Optional

from app.ocr.engine_interface import OCREngine, OCREngineError
from app.schemas.ocr import OCRResultSchema


class PaddleOCREngine(OCREngine):
    engine_name = "paddleocr"
    is_mock = False

    def __init__(self, lang: str = "en", use_angle_cls: bool = True):
        self.lang = lang
        self.use_angle_cls = use_angle_cls
        # TODO: Lazily initialize PaddleOCR here once paddleocr is installed.
        self._client = None

    def extract_text(
        self,
        inspection_id: str,
        image_path: Path,
        image_id: Optional[str] = None,
    ) -> OCRResultSchema:
        raise OCREngineError(
            "PaddleOCREngine is not implemented yet. "
            "Implement app/ocr/paddle_engine.py yourself, or explicitly set "
            "OCR_ENGINE=mock in backend/.env for isolated API integration testing."
        )
