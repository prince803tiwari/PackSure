from dataclasses import dataclass

from app.compliance.rules import ComplianceRule, DEFAULT_RULES, RuleEvaluation
from app.database.models import InspectionStatus, RuleCheckStatus
from app.extraction.product_extractor import ExtractedProductData


@dataclass(frozen=True)
class ExecutedRuleResult:
    rule: ComplianceRule
    evaluation: RuleEvaluation


def run_compliance_checks(
    extracted_data: ExtractedProductData,
    category: str,
    rules: tuple[ComplianceRule, ...] = DEFAULT_RULES,
) -> list[ExecutedRuleResult]:
    """Evaluate all applicable configured rules against extracted product data."""
    results: list[ExecutedRuleResult] = []
    for rule in rules:
        applies = (
            "*" in rule.applicable_categories
            or category in rule.applicable_categories
        )
        if not applies:
            evaluation = RuleEvaluation(
                status=RuleCheckStatus.NOT_APPLICABLE,
                explanation=f"Rule does not apply to category '{category}'.",
                extracted_text="—",
                evidence_ref="Category filter",
            )
        else:
            evaluation = rule.evaluate(extracted_data)
        results.append(ExecutedRuleResult(rule=rule, evaluation=evaluation))
    return results


def summarize_inspection_status(results: list[ExecutedRuleResult]) -> InspectionStatus:
    """
    Derive overall inspection status conservatively:
      - Any FLAGGED rule -> POTENTIAL_VIOLATION
      - Else any NEEDS_MANUAL_REVIEW -> PENDING_REVIEW
      - Else -> COMPLIANT
    """
    statuses = {r.evaluation.status for r in results}
    if RuleCheckStatus.FLAGGED in statuses:
        return InspectionStatus.POTENTIAL_VIOLATION
    if RuleCheckStatus.NEEDS_MANUAL_REVIEW in statuses:
        return InspectionStatus.PENDING_REVIEW
    return InspectionStatus.COMPLIANT
