from dataclasses import replace

from langchain_core.messages import AIMessage

from app.core.agent_v2.contracts import (
    CriticDecision,
    DraftAnswer,
    EvidenceGap,
    EvidenceGateDecision,
)
from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.policies.evidence_review import EvidenceReviewPolicy
from app.core.agent_v2.policies.retry_retrieval import RetryRetrievalPlanner
from app.core.agent_v2.prompts import NO_EVIDENCE_ANSWER
from app.core.agent_v2.runtime.tracing import trace_node


class EvidenceReviewNode:
    """Agent 1 generation gate: accept, retry once, clarify, or stop."""

    def __init__(
        self,
        *,
        policy: EvidenceReviewPolicy | None = None,
        retry_planner: RetryRetrievalPlanner | None = None,
    ):
        self.policy = policy or EvidenceReviewPolicy()
        self.retry_planner = retry_planner or RetryRetrievalPlanner()

    @trace_node("evidence_review")
    def __call__(self, state: AgentV2GraphState) -> dict:
        bundle = state["bundle"]
        pack = self.policy.review(question=state["question"], bundle=bundle)
        plan = bundle.query_plan
        if plan.requires_clarification:
            question = plan.missing_facts[0] if plan.missing_facts else None
            draft = DraftAnswer(answer_type="clarification", answer=self._clarification_answer(question))
            return {
                "evidence_pack": pack,
                "gate_decision": EvidenceGateDecision("clarify", ["missing_user_facts"]),
                "draft": draft,
                "decision": CriticDecision(verdict="partial", failed_checks=["missing_user_facts"]),
            }
        if pack.matched_rule is not None or pack.evidence_sufficiency == "sufficient":
            return {
                "evidence_pack": pack,
                "gate_decision": EvidenceGateDecision("accept"),
                "messages": [AIMessage(content="Evidence accepted for answer generation.", name="policy_evidence_agent")],
            }

        failure_reason = self._failure_reason(state=state, pack=pack)
        pack = replace(pack, failure_reason=failure_reason)
        gap = self._build_gap(state, pack.uncovered_answer_points, failure_reason)
        retry_required = self._should_retry(state=state, pack=pack)
        if pack.evidence_sufficiency == "partial" and retry_required and gap.allowed_route:
            return {
                "evidence_pack": pack,
                "evidence_gap": gap,
                "gate_decision": EvidenceGateDecision("retry", [failure_reason], gap),
            }
        if pack.evidence_sufficiency == "partial":
            return {
                "evidence_pack": pack,
                "gate_decision": EvidenceGateDecision("accept", [failure_reason]),
                "messages": [AIMessage(content="Partial evidence accepted after retry.", name="policy_evidence_agent")],
            }

        if retry_required and gap.allowed_route:
            return {
                "evidence_pack": pack,
                "evidence_gap": gap,
                "gate_decision": EvidenceGateDecision("retry", [failure_reason], gap),
            }
        draft = DraftAnswer(answer_type="no_evidence", answer=NO_EVIDENCE_ANSWER)
        return {
            "evidence_pack": pack,
            "gate_decision": EvidenceGateDecision("no_evidence", [failure_reason], gap),
            "draft": draft,
            "decision": CriticDecision(
                verdict="refuse",
                failed_checks=[failure_reason],
                unsupported_claims=pack.missing_evidence,
            ),
        }

    def _should_retry(self, *, state: AgentV2GraphState, pack) -> bool:
        checker = getattr(self.policy, "should_retry_after_review", None)
        if checker is None:
            return state.get("retrieval_retry_count", 0) == 0 and pack.evidence_sufficiency == "insufficient"
        return checker(
            bundle=state["bundle"],
            pack=pack,
            retry_count=state.get("retrieval_retry_count", 0),
        )

    def _build_gap(
        self,
        state: AgentV2GraphState,
        uncovered: list[str],
        failure_reason: str,
    ) -> EvidenceGap:
        bundle = state["bundle"]
        plan = bundle.query_plan
        point = next((item for item in plan.answer_points if item.id in uncovered), None)
        if point is None:
            point = plan.answer_points[0] if plan.answer_points else None
        section = point.kind if point and point.kind != "general" else None
        requirement = point.text if point else state["question"]
        route = bundle.retrieval_plan.primary_namespace
        route_id = bundle.retrieval_plan.route_id or plan.route_id
        route_override, route_id_override = self._retry_route_override(state["question"], route, route_id)
        route = route_override or route
        route_id = route_id_override or route_id
        retry_query = self.retry_planner.build_retry_query(
            question=state["question"],
            bundle=bundle,
            point=point,
        )
        return EvidenceGap(
            answer_point_id=point.id if point else None,
            requirement_text=requirement,
            missing_section=section,
            retry_query=retry_query or state["question"],
            allowed_route=route,
            allowed_route_id=route_id,
            reason=f"{failure_reason} after scoped retrieval",
            failure_reason=failure_reason,
        )

    def _retry_route_override(
        self,
        question: str,
        route: str | None,
        route_id: str | None,
    ) -> tuple[str | None, str | None]:
        normalized = question.lower()
        if any(term in normalized for term in ["border control", "passport control", "egate", "egates"]):
            return "arriving-in-the-uk", "uk-border-control"
        if "lost" in normalized and "passport" in normalized and any(term in normalized for term in ["enter", "travel"]):
            return "arriving-in-the-uk", "uk-border-control"
        if "right of abode" in normalized:
            return "commonwealth-british-nationals-overseas", "right-of-abode"
        return route, route_id

    def _failure_reason(self, *, state: AgentV2GraphState, pack) -> str:
        bundle = state["bundle"]
        if bundle.retrieval_plan.primary_namespace is None:
            return "namespace_mismatch"
        if not bundle.candidates:
            return "no_candidate"
        if not pack.topic_match or (
            pack.rejected_citations and not pack.accepted_citations
        ):
            return "route_mismatch"
        return "requirement_not_supported"

    def _clarification_answer(self, next_question: str | None) -> str:
        if not next_question:
            return "I need a little more information before I can answer this reliably."
        return f"I need a little more information before I can answer this reliably. {next_question}"
