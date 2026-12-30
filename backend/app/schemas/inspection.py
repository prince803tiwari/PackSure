from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.compliance import ComplianceCheckResponse
from app.schemas.ocr import OCRResultSchema


class UploadImageResponse(BaseModel):
    uploadId: str
    uploadedFiles: list[str]


class StartInspectionRequest(BaseModel):
    uploadId: str = Field(..., min_length=3, max_length=64)
    productName: str = Field(..., min_length=3, max_length=255)
    category: str = Field(..., min_length=2, max_length=120)
    manufacturer: str = Field(..., min_length=2, max_length=255)
    description: Optional[str] = Field(default="", max_length=2000)


class StartInspectionResponse(BaseModel):
    inspectionId: str
    status: str
    isMock: bool = False


class StageStateSchema(BaseModel):
    id: str
    state: str  # queued | active | done | failed
    message: Optional[str] = None


class InspectionStatusResponse(BaseModel):
    inspectionId: str
    status: str
    currentStage: Optional[str] = None
    progressPct: int
    stages: list[StageStateSchema]
    error: Optional[str] = None
    isMock: bool = False


class ExtractedInfoResponse(BaseModel):
    productName: Optional[str] = None
    manufacturer: Optional[str] = None
    netQuantity: Optional[str] = None
    mrp: Optional[str] = None
    mfgDate: Optional[str] = None
    consumerCare: Optional[str] = None
    otherDeclarations: Optional[str] = None


class InspectionSummaryResponse(BaseModel):
    id: str
    productName: str
    category: str
    manufacturer: str
    description: Optional[str] = None
    date: str  # Strictly YYYY-MM-DD for frontend date filter compatibility
    status: str  # Compliant | Potential Violation | Pending Review
    reviewer: str
    reportAvailable: bool
    isDemo: bool = False  # True only when mock OCR generated this record


class InspectionResultsResponse(InspectionSummaryResponse):
    images: list[str]
    extractedInfo: ExtractedInfoResponse
    complianceChecks: list[ComplianceCheckResponse]
    ocrEngine: Optional[str] = None
    isMock: bool = False
    ocrAverageConfidence: Optional[float] = None
    fieldMetadata: Optional[dict] = None
    ocrResults: Optional[list[OCRResultSchema]] = None
