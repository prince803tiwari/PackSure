from typing import Optional

from pydantic import BaseModel

# Maps internal canonical rule status -> exact frontend StatusBadge display label
RULE_STATUS_TO_UI = {
    "PASS": "Passed",
    "FLAGGED": "Flagged",
    "NEEDS_MANUAL_REVIEW": "Needs Manual Review",
    "NOT_APPLICABLE": "Not Applicable",
}

INSPECTION_STATUS_TO_UI = {
    "UPLOADED": "Pending Review",
    "QUEUED": "Pending Review",
    "PROCESSING": "Pending Review",
    "COMPLIANT": "Compliant",
    "POTENTIAL_VIOLATION": "Potential Violation",
    "PENDING_REVIEW": "Pending Review",
    "FAILED": "Pending Review",
}


class ComplianceCheckResponse(BaseModel):
    id: str
    ruleId: Optional[str] = None
    name: str
    ruleRef: str
    status: str  # UI label matching StatusBadge.jsx
    rawStatus: Optional[str] = None  # Canonical enum: PASS | FLAGGED | NEEDS_MANUAL_REVIEW | NOT_APPLICABLE
    severity: Optional[str] = None
    requiresManualReview: bool = False
    ruleVerified: bool = False
    explanation: str
    extractedText: str
    evidenceRef: str
    confidence: Optional[float] = None
