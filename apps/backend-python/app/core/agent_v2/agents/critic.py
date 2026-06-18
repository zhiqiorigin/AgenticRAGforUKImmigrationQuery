from __future__ import annotations

from app.core.agent.reflection.answer_support import AnswerEvidenceSupport
from app.core.agent_v2.contracts import CriticDecision, DraftAnswer, EvidencePack, RetrievalBundle
from app.core.agent_v2.tools.citation_tools import AgentV2CitationTools


class CriticAgent:
    """Final bounded verifier for the compact v2 flow."""

    def __init__(
        self,
        *,
        citation_tools: AgentV2CitationTools | None = None,
        answer_support: AnswerEvidenceSupport | None = None,
    ):
        self.citation_tools = citation_tools or AgentV2CitationTools()
        self.answer_support = answer_support or AnswerEvidenceSupport()

    def run(
        self,
        *,
        bundle: RetrievalBundle,
        evidence_pack: EvidencePack,
        draft: DraftAnswer,
        retry_count: int,
        revision_count: int,
    ) -> CriticDecision:
        if draft.answer_type == "clarification":
            return CriticDecision(
                verdict="clarify",
                checks={"missing_facts_resolved": False, "citation_required": False},
            )

        if draft.answer_type == "no_evidence":
            return CriticDecision(
                verdict="retry_retrieval" if retry_count == 0 else "refuse_no_evidence",
                checks={"evidence_sufficient": False, "topic_match": evidence_pack.topic_match},
                unsupported_claims=evidence_pack.missing_evidence,
            )

        selected_tool = "fee_rule" if draft.answer_type == "rule_answer" else "vector_retrieval"
        matched_rule_id = evidence_pack.matched_rule.rule_id if evidence_pack.matched_rule else None
        verification = self.citation_tools.verify(
            answer=draft.answer,
            citations=evidence_pack.accepted_citations,
            selected_tool=selected_tool,
            matched_rule_id=matched_rule_id,
        )
        topic_match = evidence_pack.topic_match and not self.answer_support.topic_mismatch(
            question=self._question_from_bundle(bundle),
            citations=evidence_pack.accepted_citations,
        )
        checks = {
            "citation_supported": verification.status == "approved",
            "evidence_sufficient": evidence_pack.evidence_sufficiency == "sufficient",
            "topic_match": topic_match,
            "missing_facts_resolved": not bundle.query_plan.requires_clarification,
        }
        unsupported_claims = list(verification.unsupported_claims)
        if not topic_match:
            unsupported_claims.append("accepted evidence is unrelated to the question topic")

        if not checks["evidence_sufficient"] or not topic_match:
            return CriticDecision(
                verdict="retry_retrieval" if retry_count == 0 else "refuse_no_evidence",
                checks=checks,
                unsupported_claims=unsupported_claims,
            )
        if verification.status != "approved":
            return CriticDecision(
                verdict="revise_once" if revision_count == 0 else "refuse_no_evidence",
                checks=checks,
                unsupported_claims=unsupported_claims,
                revision_instruction="Revise the answer so every concrete claim is supported by accepted citations.",
            )
        return CriticDecision(verdict="approve", checks=checks)

    def _question_from_bundle(self, bundle: RetrievalBundle) -> str:
        if bundle.retrieval_plan.semantic_queries:
            return bundle.retrieval_plan.semantic_queries[0]
        return ""
