"""
Structured Product Information Extractor
----------------------------------------
Converts raw OCR detections (text + confidence + bounding_box) into structured
fields matching the PackSure frontend contract while preserving uncertainty,
missing states, and low-confidence warnings.
"""

import re
from dataclasses import dataclass, field
from typing import Optional

from app.schemas.ocr import DetectedTextItem

LOW_CONFIDENCE_THRESHOLD = 0.80

_MRP_RE = re.compile(r"\b(mrp|maximum\s+retail\s+price|rs\.?|inr|₹)\b", re.IGNORECASE)
_NET_QTY_RE = re.compile(
    r"\b(net\s*(wt|weight|qty|quantity|vol|volume)|(\d+(?:\.\d+)?)\s*(g|gm|gms|kg|ml|l|ltr|n|nos|sheets|tablets))\b",
    re.IGNORECASE,
)
_MFG_DATE_RE = re.compile(
    r"\b(mfg|mfd|pkd|packed|date\s+of\s+mfg|best\s+before|exp|expiry|\d{2}/\d{4})\b",
    re.IGNORECASE,
)
_MFG_INFO_RE = re.compile(
    r"\b(manufactured\s+by|mktd|marketed\s+by|packed\s+by|mfg\s+by|pvt\.?\s*ltd|llp)\b",
    re.IGNORECASE,
)
_CARE_RE = re.compile(
    r"\b(consumer\s*care|customer\s*care|toll\s*free|helpline|support@|care@|email|1800-)\b",
    re.IGNORECASE,
)
_OTHER_RE = re.compile(
    r"\b(country\s+of\s+origin|made\s+in|generic\s+name|unit\s+sale\s+price|usp)\b",
    re.IGNORECASE,
)


@dataclass
class ExtractedField:
    value: Optional[str] = None
    confidence: Optional[float] = None
    status: str = "missing"  # detected | low_confidence | ambiguous | missing
    evidence_ref: str = "No matching OCR region detected"
    candidates: list[str] = field(default_factory=list)


@dataclass
class ExtractedProductData:
    product_name: ExtractedField
    manufacturer: ExtractedField
    net_quantity: ExtractedField
    mrp: ExtractedField
    mfg_date: ExtractedField
    consumer_care: ExtractedField
    other_declarations: ExtractedField

    def to_ui_dict(self) -> dict[str, Optional[str]]:
        return {
            "productName": self.product_name.value,
            "manufacturer": self.manufacturer.value,
            "netQuantity": self.net_quantity.value,
            "mrp": self.mrp.value,
            "mfgDate": self.mfg_date.value,
            "consumerCare": self.consumer_care.value,
            "otherDeclarations": self.other_declarations.value,
        }

    def to_metadata_dict(self) -> dict[str, dict]:
        return {
            name: {
                "value": f.value,
                "confidence": f.confidence,
                "status": f.status,
                "evidenceRef": f.evidence_ref,
                "candidates": f.candidates,
            }
            for name, f in [
                ("productName", self.product_name),
                ("manufacturer", self.manufacturer),
                ("netQuantity", self.net_quantity),
                ("mrp", self.mrp),
                ("mfgDate", self.mfg_date),
                ("consumerCare", self.consumer_care),
                ("otherDeclarations", self.other_declarations),
            ]
        }


def _match_field(
    detections: list[DetectedTextItem],
    pattern: re.Pattern,
    label: str,
) -> ExtractedField:
    matches = [d for d in detections if pattern.search(d.text)]
    if not matches:
        return ExtractedField(
            value=None,
            confidence=None,
            status="missing",
            evidence_ref=f"No OCR line matched {label}",
        )

    best = max(matches, key=lambda d: d.confidence)
    box_desc = f"Box {best.bounding_box}" if best.bounding_box else "Unboxed OCR text"

    if len(matches) > 1:
        status = "ambiguous" if best.confidence >= LOW_CONFIDENCE_THRESHOLD else "low_confidence"
    elif best.confidence < LOW_CONFIDENCE_THRESHOLD:
        status = "low_confidence"
    else:
        status = "detected"

    return ExtractedField(
        value=best.text.strip(),
        confidence=best.confidence,
        status=status,
        evidence_ref=f"{box_desc} (conf={best.confidence:.2f})",
        candidates=[m.text.strip() for m in matches],
    )


def extract_product_information(
    detections: list[DetectedTextItem],
    fallback_product_name: Optional[str] = None,
) -> ExtractedProductData:
    """
    Extract structured declaration candidates from raw OCR detections.
    Never discards confidence or ambiguity metadata.
    """
    if not detections:
        empty = ExtractedField(status="missing", evidence_ref="No OCR detections returned")
        return ExtractedProductData(
            product_name=ExtractedField(
                value=None,
                status="missing",
                evidence_ref=f"OCR empty (form name was '{fallback_product_name or ''}'; not treated as extracted text)",
            ),
            manufacturer=empty,
            net_quantity=empty,
            mrp=empty,
            mfg_date=empty,
            consumer_care=empty,
            other_declarations=empty,
        )

    # First highest-confidence non-keyword line acts only as a tentative product name candidate
    product_field = ExtractedField(status="missing", evidence_ref="Tentative product name not isolated")
    for det in detections:
        txt = det.text.strip()
        if txt and not (
            _MRP_RE.search(txt)
            or _NET_QTY_RE.search(txt)
            or _MFG_DATE_RE.search(txt)
            or _CARE_RE.search(txt)
            or _MFG_INFO_RE.search(txt)
        ):
            product_field = ExtractedField(
                value=txt,
                confidence=det.confidence,
                status="detected" if det.confidence >= LOW_CONFIDENCE_THRESHOLD else "low_confidence",
                evidence_ref=f"Box {det.bounding_box} (conf={det.confidence:.2f})" if det.bounding_box else "Unboxed OCR text",
                candidates=[txt],
            )
            break

    return ExtractedProductData(
        product_name=product_field,
        manufacturer=_match_field(detections, _MFG_INFO_RE, "manufacturer/packer"),
        net_quantity=_match_field(detections, _NET_QTY_RE, "net quantity"),
        mrp=_match_field(detections, _MRP_RE, "MRP"),
        mfg_date=_match_field(detections, _MFG_DATE_RE, "manufacturing/packing date"),
        consumer_care=_match_field(detections, _CARE_RE, "consumer care"),
        other_declarations=_match_field(detections, _OTHER_RE, "other mandatory declarations"),
    )
