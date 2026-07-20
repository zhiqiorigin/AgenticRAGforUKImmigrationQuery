from __future__ import annotations

from langchain_core.messages import AIMessage

from app.core.agent_v2.agents import RetrievalReflectionAgent
from app.core.agent_v2.contracts import (
    AgentIORecord,
    CriticDecision,
    DraftAnswer,
    EvidenceGateDecision,
    RetrievalPlan,
)
from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.policies.tool_policy import build_tool_queue
from app.core.agent_v2.prompts import NO_EVIDENCE_ANSWER
from app.core.agent_v2.runtime.tracing import final_content_message, trace_node


def prepare_global_diagnostic(state: AgentV2GraphState) -> dict:
    """Preserve failed scoped evidence and prepare one isolated global probe."""
    count = state.get("diagnostic_retry_count", 0) + 1
    current_plan = state["retrieval_plan"]
    diagnostic_plan = RetrievalPlan(
        primary_namespace=None,
        route_id=None,
        semantic_queries=[state["question"]],
        lexical_queries=[state["question"]],
        retrieval_profile=current_plan.retrieval_profile,
        fallback_used=True,
        allow_global_fallback=True,
        fallback_reason="global diagnostic after scoped evidence failure",
    )
    tool_queue = build_tool_queue(
        query_plan=state["query_plan"],
        retrieval_plan=diagnostic_plan,
        retry=False,
    )
    return {
        "scoped_bundle": state["bundle"],
        "scoped_evidence_pack": state["evidence_pack"],
        "scoped_evidence_gap": state["evidence_gap"],
        "retrieval_plan": diagnostic_plan,
        "tool_queue": tool_queue,
        "retrieval_phase": "global_diagnostic",
        "diagnostic_retry_count": count,
        "active_pass_id": f"diagnostic-{count}",
    }


class RetrievalReflectionNode:
    def __init__(self, *, agent: RetrievalReflectionAgent | None = None):
        self.agent = agent or RetrievalReflectionAgent()

    @trace_node("retrieval_reflection")
    async def __call__(self, state: AgentV2GraphState) -> dict:
        scoped_bundle = state["scoped_bundle"]
        scoped_pack = state["scoped_evidence_pack"]
        diagnostic = self._diagnostic_candidates(state)
        selected_route = scoped_bundle.query_plan.category or "what-you-need-to-do"
        invocation = await self.agent.reflect(
            question=state["question"],
            selected_route=selected_route,
            rewritten_query=(
                scoped_bundle.retrieval_plan.semantic_queries[0]
                if scoped_bundle.retrieval_plan.semantic_queries
                else state["question"]
            ),
            scoped_summary={
                "topic": selected_route,
                "candidate_count": len(scoped_bundle.candidates),
                "accepted_evidence_ids": [
                    item.source_id for item in scoped_pack.accepted_citations
                ],
                "evidence_sufficiency": scoped_pack.evidence_sufficiency,
                "missing_evidence": scoped_pack.missing_evidence,
                "uncovered_answer_points": scoped_pack.uncovered_answer_points,
                "failure_reason": scoped_pack.failure_reason,
            },
            diagnostic_candidates=diagnostic,
        )
        model_message = invocation.model_message
        messages = (
            [final_content_message(model_message, name="retrieval_reflection_agent")]
            if model_message is not None
            else [
                AIMessage(
                    content=invocation.decision.model_dump_json(),
                    name="retrieval_reflection_agent",
                )
            ]
        )
        return {
            "retrieval_reflection_decision": invocation.decision,
            "retrieval_reflection_feedback": invocation.decision.feedback,
            "messages": messages,
            "agent_io": [
                AgentIORecord(
                    agent="reflection_agent",
                    input={
                        "phase": "retrieval_failure_attribution",
                        "question": state["question"],
                        "selected_route": selected_route,
                        "scoped_evidence_sufficiency": scoped_pack.evidence_sufficiency,
                        "diagnostic_candidates": diagnostic,
                    },
                    output={
                        **invocation.decision.model_dump(),
                        "schema_valid": invocation.schema_valid,
                        "source": invocation.source,
                    },
                    tool_requests=[],
                )
            ],
        }

    @staticmethod
    def _diagnostic_candidates(state: AgentV2GraphState) -> list[dict]:
        return [
            {
                "evidence_id": item.chunk_id,
                "topic": item.topic_slug or item.category,
                "title": item.title,
                "section": item.section_title,
                "url": item.url,
                "content": item.content[:800],
                "score": item.score,
            }
            for item in state["bundle"].candidates[:5]
        ]


def prepare_route_retry(state: AgentV2GraphState) -> dict:
    count = state.get("route_retry_count", 0) + 1
    scoped_bundle = state["scoped_bundle"]
    previous_route = scoped_bundle.query_plan.category or "what-you-need-to-do"
    return {
        "route_retry_count": count,
        "previous_route": previous_route,
        "route_history": [*state.get("route_history", []), previous_route],
        "retrieval_phase": "route_retry",
        "active_pass_id": f"route-retry-{count}",
        "tool_queue": [],
    }


def prepare_corrective_retrieval_retry(state: AgentV2GraphState) -> dict:
    count = state.get("retrieval_retry_count", 0) + 1
    scoped_bundle = state["scoped_bundle"]
    gap = state["scoped_evidence_gap"]
    retry_plan = RetrievalPlan(
        primary_namespace=scoped_bundle.query_plan.category,
        route_id=scoped_bundle.query_plan.route_id,
        semantic_queries=[gap.retry_query, state["question"]],
        lexical_queries=[state["question"]],
        section_targets=[gap.missing_section] if gap.missing_section else [],
        retrieval_profile=scoped_bundle.retrieval_plan.retrieval_profile,
        fallback_used=True,
        allow_global_fallback=False,
        fallback_reason=state["retrieval_reflection_decision"].feedback,
    )
    tool_queue = build_tool_queue(
        query_plan=scoped_bundle.query_plan,
        retrieval_plan=retry_plan,
        retry=True,
        evidence_gap=gap,
    )
    return {
        "query_plan": scoped_bundle.query_plan,
        "retrieval_plan": retry_plan,
        "tool_queue": tool_queue,
        "retrieval_retry_count": count,
        "retry_count": count,
        "retrieval_phase": "retrieval_retry",
        "active_pass_id": f"retrieval-retry-{count}",
    }


def corrective_failure_response(state: AgentV2GraphState) -> dict:
    reflection = state.get("retrieval_reflection_decision")
    missing_facts = reflection is not None and reflection.verdict == "missing_user_facts"
    answer = (
        "I need more information to identify the relevant GOV.UK immigration route reliably."
        if missing_facts
        else NO_EVIDENCE_ANSWER
    )
    answer_type = "clarification" if missing_facts else "no_evidence"
    failed_check = reflection.verdict if reflection is not None else "corrective_retry_exhausted"
    scoped_bundle = state.get("scoped_bundle", state["bundle"])
    scoped_pack = state.get("scoped_evidence_pack", state["evidence_pack"])
    return {
        "bundle": scoped_bundle,
        "evidence_pack": scoped_pack,
        "draft": DraftAnswer(answer_type=answer_type, answer=answer),
        "decision": CriticDecision(
            verdict="partial" if missing_facts else "refuse",
            failed_checks=[failed_check],
        ),
        "gate_decision": EvidenceGateDecision(
            "clarify" if missing_facts else "no_evidence",
            [failed_check],
        ),
    }
