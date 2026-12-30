"""
STRICTLY SEPARATED MOCK OCR ENGINE (FOR INTEGRATION TESTING ONLY)
----------------------------------------------------------------
Never enable this in production or present its output as real OCR.
Every response returned by this engine explicitly sets:
  - engine = "mock_ocr"
  - is_mock = True
"""

from pathlib import Path
from typing import Optional

from app.ocr.engine_interface import OCREngine
from app.schemas.ocr import DetectedTextItem, OCRResultSchema


class MockOCREngine(OCREngine):
    engine_name = "mock_ocr"
    is_mock = True

    def extract_text(
        self,
        inspection_id: str,
        image_path: Path,
        image_id: Optional[str] = None,
    ) -> OCRResultSchema:
        items = [
            DetectedTextItem(
                text="[MOCK OCR] Sunrise Sample Oats",
                confidence=0.96,
                bounding_box=[[40, 40], [320, 40], [320, 80], [40, 80]],
            ),
            DetectedTextItem(
                text="[MOCK OCR] Net Weight: 500 g",
                confidence=0.94,
                bounding_box=[[40, 100], [260, 100], [260, 132], [40, 132]],
            ),
            DetectedTextItem(
                text="[MOCK OCR] MRP Rs. 199.00 (incl. of all taxes)",
                confidence=0.95,
                bounding_box=[[40, 150], [380, 150], [380, 184], [40, 184]],
            ),
            DetectedTextItem(
                text="[MOCK OCR] Mfg Date: 11/2026",
                confidence=0.72,
                bounding_box=[[40, 200], [260, 200], [260, 232], [40, 232]],
            ),
            DetectedTextItem(
                text="[MOCK OCR] Packed by: Sample Foods Pvt. Ltd., Pune - 411026",
                confidence=0.91,
                bounding_box=[[40, 250], [460, 250], [460, 286], [40, 286]],
            ),
            DetectedTextItem(
                text="[MOCK OCR] Consumer Care: 1800-000-0101",
                confidence=0.88,
                bounding_box=[[40, 300], [340, 300], [340, 332], [40, 332]],
            ),
        ]
        avg = round(sum(i.confidence for i in items) / len(items), 4)
        return OCRResultSchema(
            inspection_id=inspection_id,
            image_id=image_id,
            engine=self.engine_name,
            is_mock=True,
            detected_text=items,
            average_confidence=avg,
        )
