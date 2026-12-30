"""Initial PackSure database schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-30
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "inspections",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("upload_id", sa.String(length=64), nullable=True, unique=True),
        sa.Column("product_name", sa.String(length=255), nullable=False),
        sa.Column("category", sa.String(length=120), nullable=False),
        sa.Column("manufacturer", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("reviewer", sa.String(length=120), nullable=True),
        sa.Column("current_stage", sa.String(length=40), nullable=True),
        sa.Column("progress_pct", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("stage_states", sa.JSON(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("is_mock", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("ocr_engine", sa.String(length=60), nullable=True),
        sa.Column("inspection_date", sa.String(length=10), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_inspections_upload_id", "inspections", ["upload_id"], unique=True)
    op.create_index("ix_inspections_status", "inspections", ["status"])
    op.create_index("ix_inspections_inspection_date", "inspections", ["inspection_date"])

    op.create_table(
        "uploaded_images",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("upload_id", sa.String(length=64), nullable=False),
        sa.Column("inspection_id", sa.String(length=64), sa.ForeignKey("inspections.id", ondelete="CASCADE"), nullable=True),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("stored_filename", sa.String(length=255), nullable=False),
        sa.Column("relative_path", sa.String(length=512), nullable=False),
        sa.Column("preprocessed_relative_path", sa.String(length=512), nullable=True),
        sa.Column("content_type", sa.String(length=60), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("width_px", sa.Integer(), nullable=True),
        sa.Column("height_px", sa.Integer(), nullable=True),
        sa.Column("preprocessing_metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_uploaded_images_upload_id", "uploaded_images", ["upload_id"])
    op.create_index("ix_uploaded_images_inspection_id", "uploaded_images", ["inspection_id"])

    op.create_table(
        "ocr_results",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("inspection_id", sa.String(length=64), sa.ForeignKey("inspections.id", ondelete="CASCADE"), nullable=False),
        sa.Column("image_id", sa.String(length=64), sa.ForeignKey("uploaded_images.id", ondelete="SET NULL"), nullable=True),
        sa.Column("engine", sa.String(length=60), nullable=False),
        sa.Column("is_mock", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("detected_text", sa.JSON(), nullable=False),
        sa.Column("average_confidence", sa.Float(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ocr_results_inspection_id", "ocr_results", ["inspection_id"])

    op.create_table(
        "extracted_product_information",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("inspection_id", sa.String(length=64), sa.ForeignKey("inspections.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("product_name", sa.Text(), nullable=True),
        sa.Column("manufacturer", sa.Text(), nullable=True),
        sa.Column("net_quantity", sa.Text(), nullable=True),
        sa.Column("mrp", sa.Text(), nullable=True),
        sa.Column("mfg_date", sa.Text(), nullable=True),
        sa.Column("consumer_care", sa.Text(), nullable=True),
        sa.Column("other_declarations", sa.Text(), nullable=True),
        sa.Column("field_metadata", sa.JSON(), nullable=True),
        sa.Column("is_mock", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "compliance_results",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("inspection_id", sa.String(length=64), sa.ForeignKey("inspections.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rule_id", sa.String(length=64), nullable=False),
        sa.Column("rule_name", sa.String(length=180), nullable=False),
        sa.Column("rule_ref", sa.String(length=180), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("severity", sa.String(length=30), nullable=False),
        sa.Column("requires_manual_review", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("rule_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("extracted_text", sa.Text(), nullable=False),
        sa.Column("evidence_ref", sa.String(length=255), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_compliance_results_inspection_id", "compliance_results", ["inspection_id"])

    op.create_table(
        "generated_reports",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("inspection_id", sa.String(length=64), sa.ForeignKey("inspections.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("relative_path", sa.String(length=512), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("is_mock", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("generated_reports")
    op.drop_table("compliance_results")
    op.drop_table("extracted_product_information")
    op.drop_table("ocr_results")
    op.drop_table("uploaded_images")
    op.drop_table("inspections")
