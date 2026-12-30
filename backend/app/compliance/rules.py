"""
Configurable Compliance Rules Registry (DRAFT / UNVERIFIED BY DEFAULT)
----------------------------------------------------------------------
IMPORTANT:
  - Do NOT treat these automated heuristic checks as definitive legal advice.
  - Every rule explicitly carries `rule_verified = False` until reviewed
    against the latest amended Legal Metrology (Packaged Commodities) Rules, 2011.
  - Missing OCR text MUST yield NEEDS_MANUAL_REVIEW (never conclusively FLAGGED),
    because OCR failure on curved/glossy/blurred labels does not prove absence
    on the physical package.
  - Font size verification is strictly MANUAL-REVIEW-ONLY until a validated
    physical-scale calibration pipeline exists.
"""

import re
from dataclasses import dataclass
from typing import Callable

from app.database.models import RuleCheckStatus
from app.extraction.product_extractor import ExtractedProductData

_TAX_PHRASE_RE = re.compile(r"incl\.?\s*(of)?\s*all\s*tax|inclusive\s+of\s+all\s+tax", re.IGNORECASE)
_NON_STANDARD_QTY_RE = re.compile(r"\b(gms|gm|kgs|ltrs?|cc|oz)\b", re.IGNORECASE)
_EMAIL_OR_PHONE_RE = re.compile(r"(@|1800-|\+?\d[\d\s\-]{7,})", re.IGNORECASE)


@dataclass(frozen=True)
class RuleEvaluation:
    status: RuleCheckStatus
    explanation: str
    extracted_text: str
    evidence_ref: str
    confidence: float | None = None
    requires_manual_review: bool = False


@dataclass(frozen=True)
class ComplianceRule:
    rule_id: str
    name: str
    description: str
    rule_ref: str
    applicable_categories: tuple[str, ...]  # ("*",) means all categories
    severity: str  # low | medium | high
    requires_manual_review: bool
    rule_verified: bool
    evaluate: Callable[[ExtractedProductData], RuleEvaluation]


def _check_mrp(data: ExtractedProductData) -> RuleEvaluation:
    field = data.mrp
    if field.status == "missing" or not field.value:
        return RuleEvaluation(
            status=RuleCheckStatus.NEEDS_MANUAL_REVIEW,
            explanation=(
                "MRP text was not detected by OCR. Missing OCR text does not prove "
                "absence on the actual package — manual inspection is required."
            ),
            extracted_text="[Not detected by OCR]",
            evidence_ref=field.evidence_ref,
            confidence=field.confidence,
            requires_manual_review=True,
        )
    if field.status == "low_confidence":
        return RuleEvaluation(
            status=RuleCheckStatus.NEEDS_MANUAL_REVIEW,
            explanation="MRP text was detected with low OCR confidence; please verify manually.",
            extracted_text=field.value,
            evidence_ref=field.evidence_ref,
            confidence=field.confidence,
            requires_manual_review=True,
        )
    if not _TAX_PHRASE_RE.search(field.value):
        return RuleEvaluation(
            status=RuleCheckStatus.FLAGGED,
            explanation=(
                "Draft heuristic: detected MRP text does not show an 'inclusive of all taxes' "
                "phrase. Verify against the physical label and current rule amendments."
            ),
            extracted_text=field.value,
            evidence_ref=field.evidence_ref,
            confidence=field.confidence,
            requires_manual_review=True,
        )
    return RuleEvaluation(
        status=RuleCheckStatus.PASS,
        explanation="Detected MRP text includes a tax-inclusive phrase (draft automated check).",
        extracted_text=field.value,
        evidence_ref=field.evidence_ref,
        confidence=field.confidence,
    )


def _check_net_quantity(data: ExtractedProductData) -> RuleEvaluation:
    field = data.net_quantity
    if field.status == "missing" or not field.value:
        return RuleEvaluation(
            status=RuleCheckStatus.NEEDS_MANUAL_REVIEW,
            explanation="Net quantity was not detected by OCR. Verify directly on the package.",
            extracted_text="[Not detected by OCR]",
            evidence_ref=field.evidence_ref,
            confidence=field.confidence,
            requires_manual_review=True,
        )
    if field.status == "low_confidence":
        return RuleEvaluation(
            status=RuleCheckStatus.NEEDS_MANUAL_REVIEW,
            explanation="Net quantity OCR confidence is low; confirm manually.",
            extracted_text=field.value,
            evidence_ref=field.evidence_ref,
            confidence=field.confidence,
            requires_manual_review=True,
        )
    if _NON_STANDARD_QTY_RE.search(field.value):
        return RuleEvaluation(
            status=RuleCheckStatus.FLAGGED,
            explanation=(
                "Draft heuristic: detected unit text may use a non-standard abbreviation "
                "(e.g., gms/gm/kgs instead of SI symbol g/kg). Manual legal verification advised."
            ),
            extracted_text=field.value,
            evidence_ref=field.evidence_ref,
            confidence=field.confidence,
            requires_manual_review=True,
        )
    return RuleEvaluation(
        status=RuleCheckStatus.PASS,
        explanation="Net quantity candidate detected without flagged unit abbreviations (draft check).",
        extracted_text=field.value,
        evidence_ref=field.evidence_ref,
        confidence=field.confidence,
    )


def _check_manufacturer(data: ExtractedProductData) -> RuleEvaluation:
    field = data.manufacturer
    if field.status == "missing" or not field.value:
        return RuleEvaluation(
            status=RuleCheckStatus.NEEDS_MANUAL_REVIEW,
            explanation="Manufacturer/packer details were not detected by OCR; verify rear panel manually.",
            extracted_text="[Not detected by OCR]",
            evidence_ref=field.evidence_ref,
            confidence=field.confidence,
            requires_manual_review=True,
        )
    if field.status == "low_confidence":
        return RuleEvaluation(
            status=RuleCheckStatus.NEEDS_MANUAL_REVIEW,
            explanation="Manufacturer text has low OCR confidence; confirm complete name and postal address.",
            extracted_text=field.value,
            evidence_ref=field.evidence_ref,
            confidence=field.confidence,
            requires_manual_review=True,
        )
    return RuleEvaluation(
        status=RuleCheckStatus.PASS,
        explanation="Manufacturer/packer candidate detected. Confirm address completeness if required.",
        extracted_text=field.value,
        evidence_ref=field.evidence_ref,
        confidence=field.confidence,
    )


def _check_consumer_care(data: ExtractedProductData) -> RuleEvaluation:
    field = data.consumer_care
    if field.status == "missing" or not field.value:
        return RuleEvaluation(
            status=RuleCheckStatus.NEEDS_MANUAL_REVIEW,
            explanation="Consumer care text was not detected by OCR; inspect the label manually.",
            extracted_text="[Not detected by OCR]",
            evidence_ref=field.evidence_ref,
            confidence=field.confidence,
            requires_manual_review=True,
        )
    if not _EMAIL_OR_PHONE_RE.search(field.value):
        return RuleEvaluation(
            status=RuleCheckStatus.FLAGGED,
            explanation="Draft heuristic: consumer care mention lacks a clear phone number or email.",
            extracted_text=field.value,
            evidence_ref=field.evidence_ref,
            confidence=field.confidence,
            requires_manual_review=True,
        )
    if field.status == "low_confidence":
        return RuleEvaluation(
            status=RuleCheckStatus.NEEDS_MANUAL_REVIEW,
            explanation="Consumer care text OCR confidence is low; manual confirmation required.",
            extracted_text=field.value,
            evidence_ref=field.evidence_ref,
            confidence=field.confidence,
            requires_manual_review=True,
        )
    return RuleEvaluation(
        status=RuleCheckStatus.PASS,
        explanation="Consumer care contact candidate detected (draft automated check).",
        extracted_text=field.value,
        evidence_ref=field.evidence_ref,
        confidence=field.confidence,
    )


def _check_other_declarations(data: ExtractedProductData) -> RuleEvaluation:
    field = data.other_declarations
    date_field = data.mfg_date
    combined = " | ".join(
        val for val in [date_field.value, field.value] if val
    )
    if not combined:
        return RuleEvaluation(
            status=RuleCheckStatus.NEEDS_MANUAL_REVIEW,
            explanation=(
                "Packing/manufacturing date and other declarations (origin/generic name) "
                "were not detected by OCR. Verify manually on the package."
            ),
            extracted_text="[Not detected by OCR]",
            evidence_ref="No OCR matches for date/origin/generic name",
            requires_manual_review=True,
        )
    if field.status == "missing" or date_field.status in ("missing", "low_confidence"):
        return RuleEvaluation(
            status=RuleCheckStatus.NEEDS_MANUAL_REVIEW,
            explanation="Only partial supporting declarations were detected; verify remaining fields manually.",
            extracted_text=combined,
            evidence_ref=f"{date_field.evidence_ref}; {field.evidence_ref}",
            confidence=date_field.confidence or field.confidence,
            requires_manual_review=True,
        )
    return RuleEvaluation(
        status=RuleCheckStatus.PASS,
        explanation="Packing date and additional declaration text candidates detected (draft check).",
        extracted_text=combined,
        evidence_ref=field.evidence_ref,
        confidence=field.confidence,
    )


def _check_font_size(_data: ExtractedProductData) -> RuleEvaluation:
    # STRICT POLICY: Font size verification MUST remain manual-review-only until
    # physical-scale calibration and validation are implemented.
    return RuleEvaluation(
        status=RuleCheckStatus.NEEDS_MANUAL_REVIEW,
        explanation=(
            "Manual review required: automated physical font-height measurement is NOT "
            "implemented because camera-to-package scale calibration is not yet available."
        ),
        extracted_text="[Requires calibrated physical measurement]",
        evidence_ref="Principal display panel (manual verification)",
        confidence=None,
        requires_manual_review=True,
    )


DEFAULT_RULES: tuple[ComplianceRule, ...] = (
    ComplianceRule(
        rule_id="LM-MRP-001",
        name="MRP Declaration",
        description="Draft check for retail price and tax-inclusive wording.",
        rule_ref="LM(PC) Rules 2011 — Rule 6(1)(e) [Draft / Unverified]",
        applicable_categories=("*",),
        severity="high",
        requires_manual_review=False,
        rule_verified=False,
        evaluate=_check_mrp,
    ),
    ComplianceRule(
        rule_id="LM-QTY-001",
        name="Net Quantity Declaration",
        description="Draft check for presence of net quantity and common non-standard units.",
        rule_ref="LM(PC) Rules 2011 — Rule 6(1)(c) [Draft / Unverified]",
        applicable_categories=("*",),
        severity="high",
        requires_manual_review=False,
        rule_verified=False,
        evaluate=_check_net_quantity,
    ),
    ComplianceRule(
        rule_id="LM-MFG-001",
        name="Manufacturer / Packer Details",
        description="Draft check for manufacturer or packer identification text.",
        rule_ref="LM(PC) Rules 2011 — Rule 6(1)(a) [Draft / Unverified]",
        applicable_categories=("*",),
        severity="high",
        requires_manual_review=False,
        rule_verified=False,
        evaluate=_check_manufacturer,
    ),
    ComplianceRule(
        rule_id="LM-CARE-001",
        name="Consumer Care Information",
        description="Draft check for consumer care contact details.",
        rule_ref="LM(PC) Rules 2011 — Rule 6(2) [Draft / Unverified]",
        applicable_categories=("*",),
        severity="medium",
        requires_manual_review=False,
        rule_verified=False,
        evaluate=_check_consumer_care,
    ),
    ComplianceRule(
        rule_id="LM-OTH-001",
        name="Other Mandatory Declarations",
        description="Draft check for packing date, origin, or generic name mentions.",
        rule_ref="LM(PC) Rules 2011 — Rule 6(1)(b)/(d) [Draft / Unverified]",
        applicable_categories=("*",),
        severity="medium",
        requires_manual_review=False,
        rule_verified=False,
        evaluate=_check_other_declarations,
    ),
    ComplianceRule(
        rule_id="LM-FONT-001",
        name="Font Size Review",
        description="Manual-review-only placeholder until physical-scale calibration exists.",
        rule_ref="LM(PC) Rules 2011 — Rule 7 [Manual Review Only]",
        applicable_categories=("*",),
        severity="medium",
        requires_manual_review=True,
        rule_verified=False,
        evaluate=_check_font_size,
    ),
)
