"""
PackSure PDF Inspection Report Generator (ReportLab)
----------------------------------------------------
Generates downloadable compliance inspection PDF reports containing:
  - PackSure branding header
  - Prominent MOCK OCR banner when `inspection.is_mock` is True
  - Inspection metadata & reviewer status
  - Original uploaded package image (when available on disk)
  - Extracted product declarations & OCR average confidence
  - Compliance checks, rule references, evidence refs, manual-review flags
  - Automated-assessment legal disclaimer
"""

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.core.config import get_settings
from app.core.security import resolve_safe_path
from app.database.models import Inspection
from app.schemas.compliance import INSPECTION_STATUS_TO_UI, RULE_STATUS_TO_UI

NAVY = colors.HexColor("#0F213A")
TEAL = colors.HexColor("#0D9488")
SLATE = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")
WARN_BG = colors.HexColor("#FEF3C7")
WARN_TEXT = colors.HexColor("#92400E")
DANGER_TEXT = colors.HexColor("#B91C1C")
SUCCESS_TEXT = colors.HexColor("#047857")


def _safe_p(text: str | None) -> str:
    return escape(str(text or "—"))


def generate_inspection_pdf(inspection: Inspection) -> bytes:
    """Render an Inspection ORM record (with loaded relations) into PDF bytes."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"PackSure Report - {inspection.id}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "PackSureTitle",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.white,
        spaceAfter=2,
    )
    sub_style = ParagraphStyle(
        "PackSureSub",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#CBD5E1"),
    )
    section_style = ParagraphStyle(
        "PackSureSection",
        parent=styles["Heading2"],
        fontSize=11,
        textColor=NAVY,
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "PackSureBody",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=colors.HexColor("#1E293B"),
        leading=12,
    )
    warn_style = ParagraphStyle(
        "PackSureWarn",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=WARN_TEXT,
        leading=12,
    )

    story = []

    # Branding header banner
    header_table = Table(
        [
            [
                Paragraph("PackSure — Product Label Compliance Report", title_style),
                Paragraph(
                    f"<font color='#FFFFFF'><b>{_safe_p(inspection.id)}</b></font><br/>"
                    f"<font color='#CBD5E1'>{_safe_p(inspection.inspection_date)}</font>",
                    ParagraphStyle("RightHdr", parent=sub_style, alignment=2),
                ),
            ],
            [
                Paragraph(
                    "Reference: Legal Metrology (Packaged Commodities) Rules, 2011",
                    sub_style,
                ),
                Paragraph(
                    f"<font color='#5EEAD4'><b>{_safe_p(INSPECTION_STATUS_TO_UI.get(inspection.status, inspection.status))}</b></font>",
                    ParagraphStyle("RightStatus", parent=sub_style, alignment=2),
                ),
            ],
        ],
        colWidths=[125 * mm, 53 * mm],
    )
    header_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, 0), 10),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 10),
                ("LINEBELOW", (0, 1), (-1, 1), 2.5, TEAL),
            ]
        )
    )
    story.append(header_table)
    story.append(Spacer(1, 8))

    # Mock OCR transparency banner
    if inspection.is_mock:
        mock_box = Table(
            [
                [
                    Paragraph(
                        "<b>MOCK OCR INTEGRATION DATA — NOT REAL COMPUTER VISION OUTPUT:</b> "
                        "This report was generated using <code>mock_ocr</code> for testing purposes only. "
                        "Do NOT use these values as real product OCR or compliance findings.",
                        warn_style,
                    )
                ]
            ],
            colWidths=[178 * mm],
        )
        mock_box.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), WARN_BG),
                    ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#F59E0B")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ]
            )
        )
        story.append(mock_box)
        story.append(Spacer(1, 8))

    # Product & Inspection Metadata
    story.append(Paragraph("1. Inspection Summary", section_style))
    confs = [o.average_confidence for o in inspection.ocr_results if o.average_confidence is not None]
    avg_conf_text = f"{(sum(confs) / len(confs)) * 100:.1f}%" if confs else "N/A"
    summary_rows = [
        [Paragraph("<b>Product Name</b>", body_style), Paragraph(_safe_p(inspection.product_name), body_style),
         Paragraph("<b>Category</b>", body_style), Paragraph(_safe_p(inspection.category), body_style)],
        [Paragraph("<b>Manufacturer</b>", body_style), Paragraph(_safe_p(inspection.manufacturer), body_style),
         Paragraph("<b>Reviewer</b>", body_style), Paragraph(_safe_p(inspection.reviewer or "Unassigned"), body_style)],
        [Paragraph("<b>OCR Engine</b>", body_style), Paragraph(_safe_p(inspection.ocr_engine or "Not run"), body_style),
         Paragraph("<b>Avg OCR Confidence</b>", body_style), Paragraph(_safe_p(avg_conf_text), body_style)],
    ]
    if inspection.description:
        summary_rows.append([
            Paragraph("<b>Notes</b>", body_style),
            Paragraph(_safe_p(inspection.description), body_style),
            Paragraph("<b>Data Mode</b>", body_style),
            Paragraph("MOCK TEST" if inspection.is_mock else "REAL ENGINE", body_style),
        ])
    meta_table = Table(summary_rows, colWidths=[30 * mm, 59 * mm, 33 * mm, 56 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
                ("BACKGROUND", (2, 0), (2, -1), LIGHT_BG),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(meta_table)

    # Original Package Image (first available image)
    if inspection.images:
        settings = get_settings()
        try:
            img_path: Path = resolve_safe_path(settings.upload_path, inspection.images[0].relative_path)
            if img_path.exists():
                with PILImage.open(img_path) as pim:
                    w_px, h_px = pim.size
                max_w, max_h = 110 * mm, 62 * mm
                ratio = min(max_w / max(w_px, 1), max_h / max(h_px, 1))
                story.append(Paragraph("2. Original Uploaded Package Image (Evidence)", section_style))
                story.append(RLImage(str(img_path), width=w_px * ratio, height=h_px * ratio))
        except (ValueError, OSError):
            pass

    # Extracted Information
    story.append(Paragraph("3. Extracted Product Declarations", section_style))
    ext = inspection.extracted_info
    ext_rows = [
        [Paragraph("<b>Declaration Field</b>", body_style), Paragraph("<b>Extracted Text</b>", body_style)],
        [Paragraph("Product Name", body_style), Paragraph(_safe_p(ext.product_name if ext else None), body_style)],
        [Paragraph("Manufacturer / Packer", body_style), Paragraph(_safe_p(ext.manufacturer if ext else None), body_style)],
        [Paragraph("Net Quantity", body_style), Paragraph(_safe_p(ext.net_quantity if ext else None), body_style)],
        [Paragraph("MRP", body_style), Paragraph(_safe_p(ext.mrp if ext else None), body_style)],
        [Paragraph("Mfg / Packing Date", body_style), Paragraph(_safe_p(ext.mfg_date if ext else None), body_style)],
        [Paragraph("Consumer Care", body_style), Paragraph(_safe_p(ext.consumer_care if ext else None), body_style)],
        [Paragraph("Other Declarations", body_style), Paragraph(_safe_p(ext.other_declarations if ext else None), body_style)],
    ]
    ext_table = Table(ext_rows, colWidths=[46 * mm, 132 * mm], repeatRows=1)
    ext_table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(ext_table)

    # Compliance Checks
    story.append(Paragraph("4. Compliance Check Findings", section_style))
    check_rows = [
        [
            Paragraph("<b>Rule Check</b>", body_style),
            Paragraph("<b>Status</b>", body_style),
            Paragraph("<b>Explanation &amp; Evidence</b>", body_style),
        ]
    ]
    for chk in inspection.compliance_results:
        ui_status = RULE_STATUS_TO_UI.get(chk.status, chk.status)
        color_hex = (
            "#047857" if chk.status == "PASS"
            else "#B91C1C" if chk.status == "FLAGGED"
            else "#B45309"
        )
        review_note = " [Manual Review Required]" if chk.requires_manual_review else ""
        check_rows.append(
            [
                Paragraph(f"<b>{_safe_p(chk.rule_name)}</b><br/><font size='7' color='#64748B'>{_safe_p(chk.rule_ref)}</font>", body_style),
                Paragraph(f"<font color='{color_hex}'><b>{_safe_p(ui_status)}</b></font><br/><font size='7'>{_safe_p(chk.status)}</font>", body_style),
                Paragraph(
                    f"{_safe_p(chk.explanation)}{review_note}<br/>"
                    f"<font size='7.5' color='#475569'><b>Text:</b> {_safe_p(chk.extracted_text)}<br/>"
                    f"<b>Evidence:</b> {_safe_p(chk.evidence_ref)}</font>",
                    body_style,
                ),
            ]
        )

    chk_table = Table(check_rows, colWidths=[48 * mm, 32 * mm, 98 * mm], repeatRows=1)
    chk_table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(chk_table)

    # Disclaimer footer box
    story.append(Spacer(1, 12))
    disclaimer = Table(
        [
            [
                Paragraph(
                    "<b>Automated Assessment Disclaimer:</b> This report is produced by PackSure to assist "
                    "human reviewers in inspecting packaged product labels. Automated OCR extractions and "
                    "draft rule heuristics are NOT legally binding determinations, certifications, or proof "
                    "of compliance or non-compliance under the Legal Metrology (Packaged Commodities) Rules, 2011. "
                    "All flagged items, missing detections, and font-size checks require manual verification "
                    "against the physical package.",
                    ParagraphStyle("Disc", parent=body_style, fontSize=7.5, textColor=SLATE),
                )
            ]
        ],
        colWidths=[178 * mm],
    )
    disclaimer.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(disclaimer)

    doc.build(story)
    return buffer.getvalue()
