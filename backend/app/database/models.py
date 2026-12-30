from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class InspectionStatus(str, Enum):
    UPLOADED = "UPLOADED"
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    COMPLIANT = "COMPLIANT"
    POTENTIAL_VIOLATION = "POTENTIAL_VIOLATION"
    PENDING_REVIEW = "PENDING_REVIEW"
    FAILED = "FAILED"


class RuleCheckStatus(str, Enum):
    PASS = "PASS"
    FLAGGED = "FLAGGED"
    NEEDS_MANUAL_REVIEW = "NEEDS_MANUAL_REVIEW"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class Inspection(Base):
    __tablename__ = "inspections"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    upload_id: Mapped[Optional[str]] = mapped_column(String(64), unique=True, index=True, nullable=True)

    product_name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(120), nullable=False)
    manufacturer: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    status: Mapped[str] = mapped_column(
        String(40), default=InspectionStatus.UPLOADED.value, nullable=False, index=True
    )
    reviewer: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, default="Unassigned")

    # Pipeline tracking (for async polling)
    current_stage: Mapped[Optional[str]] = mapped_column(String(40), nullable=True, default="upload")
    progress_pct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    stage_states: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Clear mock transparency flag
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ocr_engine: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)

    # YYYY-MM-DD string matching existing frontend filter contract
    inspection_date: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    images: Mapped[list["UploadedImage"]] = relationship(
        back_populates="inspection", cascade="all, delete-orphan"
    )
    ocr_results: Mapped[list["OCRResult"]] = relationship(
        back_populates="inspection", cascade="all, delete-orphan"
    )
    extracted_info: Mapped[Optional["ExtractedProductInformation"]] = relationship(
        back_populates="inspection", uselist=False, cascade="all, delete-orphan"
    )
    compliance_results: Mapped[list["ComplianceResult"]] = relationship(
        back_populates="inspection", cascade="all, delete-orphan"
    )
    generated_report: Mapped[Optional["GeneratedReport"]] = relationship(
        back_populates="inspection", uselist=False, cascade="all, delete-orphan"
    )


class UploadedImage(Base):
    __tablename__ = "uploaded_images"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    upload_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    inspection_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("inspections.id", ondelete="CASCADE"), nullable=True, index=True
    )

    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    relative_path: Mapped[str] = mapped_column(String(512), nullable=False)
    preprocessed_relative_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)

    content_type: Mapped[str] = mapped_column(String(60), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    width_px: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    height_px: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    preprocessing_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    inspection: Mapped[Optional["Inspection"]] = relationship(back_populates="images")


class OCRResult(Base):
    __tablename__ = "ocr_results"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    inspection_id: Mapped[str] = mapped_column(
        ForeignKey("inspections.id", ondelete="CASCADE"), nullable=False, index=True
    )
    image_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("uploaded_images.id", ondelete="SET NULL"), nullable=True
    )

    engine: Mapped[str] = mapped_column(String(60), nullable=False)
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # List of {text, confidence, bounding_box}
    detected_text: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    average_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    inspection: Mapped["Inspection"] = relationship(back_populates="ocr_results")
    image: Mapped[Optional["UploadedImage"]] = relationship()


class ExtractedProductInformation(Base):
    __tablename__ = "extracted_product_information"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    inspection_id: Mapped[str] = mapped_column(
        ForeignKey("inspections.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    product_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    manufacturer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    net_quantity: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mrp: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mfg_date: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    consumer_care: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    other_declarations: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Confidence scores & flags per field (never discard uncertainty)
    field_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    inspection: Mapped["Inspection"] = relationship(back_populates="extracted_info")


class ComplianceResult(Base):
    __tablename__ = "compliance_results"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    inspection_id: Mapped[str] = mapped_column(
        ForeignKey("inspections.id", ondelete="CASCADE"), nullable=False, index=True
    )

    rule_id: Mapped[str] = mapped_column(String(64), nullable=False)
    rule_name: Mapped[str] = mapped_column(String(180), nullable=False)
    rule_ref: Mapped[str] = mapped_column(String(180), nullable=False)
    # Canonical status: PASS | FLAGGED | NEEDS_MANUAL_REVIEW | NOT_APPLICABLE
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    severity: Mapped[str] = mapped_column(String(30), nullable=False, default="medium")
    requires_manual_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    rule_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_ref: Mapped[str] = mapped_column(String(255), nullable=False)
    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    inspection: Mapped["Inspection"] = relationship(back_populates="compliance_results")


class GeneratedReport(Base):
    __tablename__ = "generated_reports"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    inspection_id: Mapped[str] = mapped_column(
        ForeignKey("inspections.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    relative_path: Mapped[str] = mapped_column(String(512), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    inspection: Mapped["Inspection"] = relationship(back_populates="generated_report")
