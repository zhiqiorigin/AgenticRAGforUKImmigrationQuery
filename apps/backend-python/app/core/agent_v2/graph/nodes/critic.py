import json

from langchain_core.messages import AIMessage

from app.core.agent_v2.contracts import CriticDecision, DraftAnswer, EvidencePack, RetrievalBundle
from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.policies.evidence_support import AnswerEvidenceSupport
from app.core.agent_v2.tools.citations import CitationTools
from app.core.agent_v2.runtime.tracing import trace_node


class CriticNode:
    def __init__(
        self,
        *,
        citation_tools: CitationTools | None = None,
        answer_support: AnswerEvidenceSupport | None = None,
    ):
        self.citation_tools = citation_tools or CitationTools()
        self.answer_support = answer_support or AnswerEvidenceSupport()

    @trace_node("critic")
    def __call__(self, state: AgentV2GraphState) -> dict:
        decision = self.run(
            bundle=state["bundle"],
            evidence_pack=state["evidence_pack"],
            draft=state["draft"],
            retry_count=state.get("retry_count", 0),
            revision_count=state.get("revision_count", 0),
        )
        return {
            "decision": decision,
            "messages": [
                AIMessage(
                    content=json.dumps(
                        {
                            "verdict": decision.verdict,
                            "checks": decision.checks,
                            "unsupported_claims": decision.unsupported_claims,
                            "revision_instruction": decision.revision_instruction,
                        }
                    ),
                    name="critic_agent",
                )
            ],
        }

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
        accepted_ids = {citation.source_id for citation in evidence_pack.accepted_citations}
        claim_citation_coverage = bool(draft.claim_to_citation_ids) and all(
            source_ids and set(source_ids) <= accepted_ids
            for source_ids in draft.claim_to_citation_ids.values()
        )
        evidence_usable = evidence_pack.evidence_sufficiency in {"sufficient", "partial"}
        checks = {
            "citation_supported": verification.status == "approved",
            "evidence_sufficient": evidence_usable,
            "answer_points_complete": not evidence_pack.uncovered_answer_points,
            "claim_citation_coverage": claim_citation_coverage,
            "high_risk_claims_supported": verification.status == "approved",
            "topic_match": topic_match,
            "missing_facts_resolved": not bundle.query_plan.requires_clarification,
        }
        unsupported_claims = list(verification.unsupported_claims)
        unsupported_claims.extend(
            f"uncovered answer point: {point_id}"
            for point_id in evidence_pack.uncovered_answer_points
        )
        if not topic_match:
            unsupported_claims.append("accepted evidence is unrelated to the question topic")

        if not evidence_usable or not topic_match:
            return CriticDecision(
                verdict="retry_retrieval" if retry_count == 0 else "refuse_no_evidence",
                checks=checks,
                unsupported_claims=unsupported_claims,
            )
        if verification.status != "approved" or not claim_citation_coverage:
            return CriticDecision(
                verdict="revise_once" if revision_count == 0 else "refuse_no_evidence",
                checks=checks,
                unsupported_claims=unsupported_claims,
                revision_instruction="Revise the answer so every concrete claim is supported by accepted citations.",
            )
        return CriticDecision(
            verdict="approve",
            checks=checks,
            unsupported_claims=unsupported_claims,
        )

    def _question_from_bundle(self, bundle: RetrievalBundle) -> str:
        return bundle.retrieval_plan.semantic_queries[0] if bundle.retrieval_plan.semantic_queries else ""
