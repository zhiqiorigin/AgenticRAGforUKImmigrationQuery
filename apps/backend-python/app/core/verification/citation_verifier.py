from __future__ import annotations

from dataclasses import dataclass, field

from app.schemas.citation import Citation


APPROVED = "approved"
NEEDS_CITATION = "needs_citation"
UNSUPPORTED = "unsupported"
NOT_APPLICABLE = "not_applicable"


@dataclass(frozen=True)
class VerificationResult:
    status: str
    checks: list[str] = field(default_factory=list)
    unsupported_claims: list[str] = field(default_factory=list)


class CitationVerifier:
    def verify(
        self,
        *,
        answer: str,
        citations: list[Citation],
        selected_tool: str | None,
        matched_rule_id: str | None = None,
        expected_amount: str | None = None,
    ) -> VerificationResult:
        if selected_tool == "clarification":
            return VerificationResult(
                status=NOT_APPLICABLE,
                checks=["clarification response does not require citations"],
            )

        if not citations:
            return VerificationResult(
                status=NEEDS_CITATION,
                checks=["no citations attached"],
                unsupported_claims=["answer has no citation support"],
            )

        checks = ["at least one citation attached"]

        if selected_tool == "fee_rule":
            return self._verify_fee_rule_answer(
                answer=answer,
                citations=citations,
                matched_rule_id=matched_rule_id,
                expected_amount=expected_amount,
                checks=checks,
            )

        checks.append("hybrid retrieval answer has citation candidates")
        return VerificationResult(status=APPROVED, checks=checks)

    def _verify_fee_rule_answer(
        self,
        *,
        answer: str,
        citations: list[Citation],
        matched_rule_id: str | None,
        expected_amount: str | None,
        checks: list[str],
    ) -> VerificationResult:
        unsupported_claims: list[str] = []

        if matched_rule_id:
            if any(citation.source_id == matched_rule_id for citation in citations):
                checks.append("matched fee rule citation attached")
            else:
                unsupported_claims.append("matched fee rule citation missing")
        else:
            unsupported_claims.append("fee answer has no matched rule id")

        if expected_amount:
            normalized_answer = _normalize_money_text(answer)
            normalized_amount = _normalize_money_text(expected_amount)
            if normalized_amount in normalized_answer:
                checks.append("fee amount appears in answer")
            else:
                unsupported_claims.append("fee amount is missing from answer")

        if unsupported_claims:
            return VerificationResult(
                status=UNSUPPORTED,
                checks=checks,
                unsupported_claims=unsupported_claims,
            )

        return VerificationResult(status=APPROVED, checks=checks)


def _normalize_money_text(value: str) -> str:
    return (
        value.lower()
        .replace("gbp", "")
        .replace("£", "")
        .replace(",", "")
        .strip()
    )
