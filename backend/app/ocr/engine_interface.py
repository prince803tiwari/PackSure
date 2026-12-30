from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional

from app.schemas.ocr import OCRResultSchema


class OCREngineError(RuntimeError):
    """Raised when an OCR engine fails or is not yet implemented."""


class OCREngine(ABC):
    """
    Abstract interface decoupling PackSure from any specific OCR implementation.

    To plug in your own PaddleOCR implementation, complete `PaddleOCREngine`
    inside `app/ocr/paddle_engine.py`.
    """

    engine_name: str = "unknown"
    is_mock: bool = False

    @abstractmethod
    def extract_text(
        self,
        inspection_id: str,
        image_path: Path,
        image_id: Optional[str] = None,
    ) -> OCRResultSchema:
        """
        Run OCR on an image file (original or preprocessed) and return
        structured text detections with confidence scores and bounding boxes.
        """
