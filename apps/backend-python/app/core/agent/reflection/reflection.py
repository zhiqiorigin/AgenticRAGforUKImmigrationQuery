"""Reflection Agent for bounded answer verification feedback."""

from app.core.agent.reflection.answer_support import AnswerEvidenceSupport
from app.core.agent.reflection.contracts import CandidateAnswer, ReflectionVerdict


class ReflectionAgent:
    """Checks candidate answers and returns deterministic structured verdicts."""

    def __init__(self, *, answer_support: AnswerEvidenceSupport | None = None):
        self.answer_support = answer_support or AnswerEvidenceSupport()

    def reflect(self, candidate: CandidateAnswer) -> ReflectionVerdict:
        if candidate.selected_tool == "clarification":
            return ReflectionVerdict(
                decision="ask_clarification",
                checks={
                    "citation_supported": True,
                    "rule_exact": True,
                    "evidence_sufficient": True,
                    "missing_facts_resolved": False,
                    "unsupported_claims_found": False,
                },
                clarification_question=_first_missing_evidence(candidate),
            )

        citation_supported = bool(candidate.citations)
        rule_exact = self._rule_exact(candidate)
        evidence_sufficient = self._evidence_sufficient(candidate)
        question_evidence_topic_mismatch = self._question_evidence_topic_mismatch(candidate)
        answer_evidence_aligned = self._answer_evidence_aligned(candidate)
        answer_admits_insufficient_evidence = self._answer_admits_insufficient_evidence(candidate.answer)
        if question_evidence_topic_mismatch or (answer_admits_insufficient_evidence and not candidate.citations):
            evidence_sufficient = False
        unsupported_claims = self._unsupported_claims(
            candidate=candidate,
            citation_supported=citation_supported,
            rule_exact=rule_exact,
            evidence_sufficient=evidence_sufficient,
            answer_evidence_aligned=answer_evidence_aligned,
            question_evidence_topic_mismatch=question_evidence_topic_mismatch,
            answer_admits_insufficient_evidence=answer_admits_insufficient_evidence,
        )
        checks = {
            "citation_supported": citation_supported,
            "rule_exact": rule_exact,
            "evidence_sufficient": evidence_sufficient,
            "answer_evidence_aligned": answer_evidence_aligned,
            "question_evidence_topic_mismatch": question_evidence_topic_mismatch,
            "missing_facts_resolved": True,
            "unsupported_claims_found": bool(unsupported_claims),
        }
        if not evidence_sufficient:
            return ReflectionVerdict(
                decision="refuse_no_evidence",
                checks=checks,
                unsupported_claims=unsupported_claims,
                revision_instructions="Do not answer with policy claims until GOV.UK evidence is available.",
            )
        if answer_admits_insufficient_evidence or not citation_supported or not rule_exact or not answer_evidence_aligned:
            return ReflectionVerdict(
                decision="revise",
                checks=checks,
                unsupported_claims=unsupported_claims,
                revision_instructions=(
                    "Revise the answer against the retrieved GOV.UK evidence instead of refusing "
                    "when usable citations are available."
                    if answer_admits_insufficient_evidence
                    else "Revise the answer so every policy claim is supported by the evidence pack."
                ),
            )
        return ReflectionVerdict(decision="approve", checks=checks)

    def _rule_exact(self, candidate: CandidateAnswer) -> bool:
        if candidate.selected_tool != "fee_rule":
            return True
        if not candidate.matched_rule_id:
            return False
        return any(citation.source_id == candidate.matched_rule_id for citation in candidate.citations)

    def _answer_evidence_aligned(self, candidate: CandidateAnswer) -> bool:
        if candidate.selected_tool in {"clarification", "fee_rule"}:
            return True
        return self.answer_support.aligned(
            answer=candidate.answer,
            citations=candidate.evidence_pack.citations,
            question=candidate.question,
        )

    def _question_evidence_topic_mismatch(self, candidate: CandidateAnswer) -> bool:
        if candidate.selected_tool in {"clarification", "fee_rule"}:
            return False
        return self.answer_support.topic_mismatch(
            question=candidate.question,
            citations=candidate.evidence_pack.citations,
        )

    def _evidence_sufficient(self, candidate: CandidateAnswer) -> bool:
        if candidate.evidence_pack.evidence_sufficiency in {"insufficient", "low"}:
            return False
        return bool(candidate.citations) or bool(candidate.matched_rule_id)

    def _unsupported_claims(
        self,
        *,
        candidate: CandidateAnswer,
        citation_supported: bool,
        rule_exact: bool,
        evidence_sufficient: bool,
        answer_evidence_aligned: bool,
        question_evidence_topic_mismatch: bool,
        answer_admits_insufficient_evidence: bool,
    ) -> list[str]:
        claims: list[str] = []
        if question_evidence_topic_mismatch:
            claims.append("attached GOV.UK evidence is unrelated to the question topic")
        if answer_admits_insufficient_evidence:
            claims.append("answer admits available GOV.UK evidence is insufficient")
        if not evidence_sufficient:
            claims.append("answer has no sufficient GOV.UK evidence")
        if not citation_supported:
            claims.append("answer has no citation support")
        if citation_supported and evidence_sufficient and not answer_evidence_aligned:
            claims.append("answer does not align with the attached GOV.UK evidence")
        if candidate.selected_tool == "fee_rule" and not rule_exact:
            claims.append("fee answer is not backed by the matched rule citation")
        return claims

    def _answer_admits_insufficient_evidence(self, answer: str) -> bool:
        normalized = answer.lower()
        return any(
            phrase in normalized
            for phrase in [
                "could not find enough relevant gov.uk evidence",
                "available gov.uk evidence is not enough",
                "not enough relevant gov.uk evidence",
                "not enough to answer reliably",
                "no gov.uk context or evidence",
                "available gov.uk evidence does not cover",
                "no information on uk visas",
            ]
        )


def _first_missing_evidence(candidate: CandidateAnswer) -> str | None:
    if not candidate.evidence_pack.missing_evidence:
        return None
    return candidate.evidence_pack.missing_evidence[0]
