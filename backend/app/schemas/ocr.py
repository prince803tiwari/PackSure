from typing import Optional

from pydantic import BaseModel, Field


class DetectedTextItem(BaseModel):
    text: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    # 4-point polygon [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
    bounding_box: list[list[float]] = Field(default_factory=list)


class OCRResultSchema(BaseModel):
    inspection_id: str
    image_id: Optional[str] = None
    engine: str
    is_mock: bool
    detected_text: list[DetectedTextItem] = Field(default_factory=list)
    average_confidence: Optional[float] = None
    error_message: Optional[str] = None
