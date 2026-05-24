"""Evidence packaging helpers for Policy Evidence and Reflection agents."""

from app.core.agent.reflection.contracts import EvidencePack
from app.schemas.citation import Citation


LOW_EVIDENCE_SCORE_THRESHOLD = 0.15


class EvidencePackBuilder:
    def from_citations(
        self,
        citations: list[Citation],
        *,
        selected_tool: str | None = None,
        matched_rule_id: str | None = None,
        missing_evidence: list[str] | None = None,
    ) -> EvidencePack:
        evidence_sufficiency = self._evidence_sufficiency(citations, matched_rule_id=matched_rule_id)
        return EvidencePack(
            citations=citations,
            selected_tool=selected_tool,
            matched_rule_id=matched_rule_id,
            evidence_sufficiency=evidence_sufficiency,
            missing_evidence=missing_evidence or [],
        )

    def _evidence_sufficiency(self, citations: list[Citation], *, matched_rule_id: str | None) -> str:
        if matched_rule_id:
            return "sufficient"
        if not citations:
            return "insufficient"
        best_score = max(citation.score for citation in citations)
        if best_score < LOW_EVIDENCE_SCORE_THRESHOLD:
            return "low"
        return "sufficient"
