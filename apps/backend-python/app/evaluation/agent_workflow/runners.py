from __future__ import annotations

from collections.abc import Awaitable, Callable
from time import perf_counter
from typing import Any

from sqlalchemy.orm import Session

from app.core.agent_v2.agents import QueryPlanningAgent, SafetyReflectionAgent
from app.core.agent_v2.service import AgentV2Service
from app.core.agent_v2.policies.pseudo_relevance_feedback import (
    build_prf_query,
    extract_bounded_prf_terms,
)
from app.core.retrieval.service import RetrievalService
from app.evaluation.agent_workflow.schemas import (
    Agent1CaseV1,
    AgentExecutionStageV2,
    AgentHandoffV2,
    ReflectionCaseV1,
    WorkflowCaseV1,
    WorkflowExecutionRecordV2,
)
from app.evaluation.core.classifiers import classify_answer_type
from app.evaluation.core.retrieval_eval import (
    HYBRID_STAGE_RERANKED_TOP_K,
    RetrievalCandidate,
    candidates_from_hybrid_trace,
    hit_rate_at_k,
    recall_at_k,
    reciprocal_rank,
)


RetrievalComparator = Callable[[Agent1CaseV1, str, str, str], Awaitable[dict[str, Any]]]


async def run_agent1_cases(
    cases: list[Agent1CaseV1],
    *,
    agent: QueryPlanningAgent,
    retrieval_comparator: RetrievalComparator | None = None,
) -> list[dict[str, Any]]:
    rows = []
    for case in cases:
        started = perf_counter()
        invocation = await agent.plan(question=case.question, allow_fallback=True)
        retrieval = (
            await retrieval_comparator(
                case,
                invocation.decision.rewritten_query,
                invocation.decision.route,
                invocation.rewrite_mode,
            )
            if retrieval_comparator is not None
            else {"original_mrr": None, "rewritten_mrr": None, "fused_mrr": None}
        )
        original_mrr = retrieval.get("original_mrr")
        rewritten_mrr = retrieval.get("rewritten_mrr")
        fused_mrr = retrieval.get("fused_mrr")
        delta = (
            float(rewritten_mrr) - float(original_mrr)
            if original_mrr is not None and rewritten_mrr is not None
            else None
        )
        normalized_rewrite = invocation.decision.rewritten_query.lower()
        fused_mrr_gain = metric_delta(fused_mrr, original_mrr)
        rewrite_recall_gain = metric_delta(
            retrieval.get("rewritten_recall_at_5"), retrieval.get("original_recall_at_5")
        )
        fused_recall_gain = metric_delta(
            retrieval.get("fused_recall_at_5"), retrieval.get("original_recall_at_5")
        )
        rewrite_hit_gain = metric_delta(
            retrieval.get("rewritten_hit_at_5"), retrieval.get("original_hit_at_5")
        )
        fused_hit_gain = metric_delta(
            retrieval.get("fused_hit_at_5"), retrieval.get("original_hit_at_5")
        )
        fused_deltas = [
            value for value in (fused_mrr_gain, fused_recall_gain, fused_hit_gain) if value is not None
        ]
        fused_harmed = bool(fused_deltas) and any(value < 0 for value in fused_deltas) and not any(
            value > 0 for value in fused_deltas
        )
        rewrite_success = bool(fused_deltas) and any(value > 0 for value in fused_deltas) and not any(
            value < 0 for value in fused_deltas
        )
        rows.append(
            {
                "case_id": case.id,
                "split": case.split,
                "question": case.question,
                "gold_route": case.gold_route,
                "acceptable_routes": case.acceptable_routes,
                "predicted_route": invocation.decision.route,
                "rewritten_query": invocation.decision.rewritten_query,
                "schema_valid": invocation.schema_valid,
                "source": invocation.source,
                "validation_error": invocation.validation_error,
                "rewrite_mode": invocation.rewrite_mode,
                "rewrite_reason": invocation.rewrite_reason,
                # Accuracy evaluates the production Agent decision, including its
                # deterministic fallback. Raw model contract compliance remains
                # visible through the separate schema_valid metric.
                "route_correct": invocation.decision.route in case.acceptable_routes,
                "strict_primary_route_correct": invocation.decision.route == case.gold_route,
                "term_preservation_rate": (
                    round(
                        sum(1 for term in case.must_preserve_terms if term.lower() in normalized_rewrite)
                        / len(case.must_preserve_terms),
                        4,
                    )
                    if case.must_preserve_terms
                    else None
                ),
                "added_constraint_violation": any(
                    term.lower() in normalized_rewrite for term in case.forbidden_added_constraints
                ),
                "original_mrr": original_mrr,
                "rewritten_mrr": rewritten_mrr,
                "fused_mrr": fused_mrr,
                "prf_query": retrieval.get("prf_query"),
                "prf_terms": retrieval.get("prf_terms") or [],
                "rewrite_mrr_gain": round(delta, 4) if delta is not None else None,
                "rewrite_harmed": delta < 0 if delta is not None else None,
                "fused_mrr_gain": fused_mrr_gain,
                "original_recall_at_5": retrieval.get("original_recall_at_5"),
                "rewritten_recall_at_5": retrieval.get("rewritten_recall_at_5"),
                "fused_recall_at_5": retrieval.get("fused_recall_at_5"),
                "rewrite_recall_at_5_gain": rewrite_recall_gain,
                "fused_recall_at_5_gain": fused_recall_gain,
                "original_hit_at_5": retrieval.get("original_hit_at_5"),
                "rewritten_hit_at_5": retrieval.get("rewritten_hit_at_5"),
                "fused_hit_at_5": retrieval.get("fused_hit_at_5"),
                "rewrite_hit_at_5_gain": rewrite_hit_gain,
                "fused_hit_at_5_gain": fused_hit_gain,
                "fused_rewrite_harmed": fused_harmed,
                "rewrite_success": rewrite_success,
                "latency_ms": round((perf_counter() - started) * 1000, 3),
            }
        )
    return rows


class LiveRetrievalComparator:
    def __init__(self, *, db: Session, top_k: int = 5, knowledge_base_id: str | None = None):
        self.db = db
        self.top_k = top_k
        self.knowledge_base_id = knowledge_base_id
        self.service = RetrievalService()

    async def __call__(
        self,
        case: Agent1CaseV1,
        rewritten_query: str,
        predicted_route: str,
        rewrite_mode: str,
    ) -> dict[str, Any]:
        # D1 isolates rewrite quality inside the reviewed topic. Route quality is
        # reported separately and must not contaminate retrieval-rewrite metrics.
        namespace = case.gold_namespace
        original, original_results = await self._candidates(
            query=case.question, namespace=namespace
        )
        rewritten = (
            original
            if rewritten_query.strip().lower() == case.question.strip().lower()
            else (await self._candidates(query=rewritten_query, namespace=namespace))[0]
        )
        prf_terms = (
            extract_bounded_prf_terms(
                candidates=original_results,
                selected_topic=namespace,
            )
            if rewrite_mode in {"expand", "multi_intent"}
            else []
        )
        prf_query = build_prf_query(original_query=case.question, terms=prf_terms)
        prf_candidates = (
            (await self._candidates(query=prf_query, namespace=namespace))[0]
            if prf_query is not None
            else []
        )
        fused = reciprocal_rank_fuse(
            [original, rewritten, prf_candidates], top_k=self.top_k
        )
        return {
            "prf_query": prf_query,
            "prf_terms": prf_terms,
            "original_mrr": reciprocal_rank(candidates=original, relevant_sources=case.gold_sources),
            "rewritten_mrr": reciprocal_rank(candidates=rewritten, relevant_sources=case.gold_sources),
            "fused_mrr": reciprocal_rank(candidates=fused, relevant_sources=case.gold_sources),
            "original_recall_at_5": recall_at_k(candidates=original, relevant_sources=case.gold_sources, k=5),
            "rewritten_recall_at_5": recall_at_k(candidates=rewritten, relevant_sources=case.gold_sources, k=5),
            "fused_recall_at_5": recall_at_k(candidates=fused, relevant_sources=case.gold_sources, k=5),
            "original_hit_at_5": hit_rate_at_k(candidates=original, relevant_sources=case.gold_sources, k=5),
            "rewritten_hit_at_5": hit_rate_at_k(candidates=rewritten, relevant_sources=case.gold_sources, k=5),
            "fused_hit_at_5": hit_rate_at_k(candidates=fused, relevant_sources=case.gold_sources, k=5),
        }

    async def _candidates(
        self, *, query: str, namespace: str
    ) -> tuple[list[RetrievalCandidate], list]:
        result = await self.service.search_with_trace(
            db=self.db,
            query=query,
            top_k=self.top_k,
            knowledge_base_id=self.knowledge_base_id,
            category=namespace,
            namespace=namespace,
        )
        candidates = candidates_from_hybrid_trace(result.trace, top_k=self.top_k)[
            HYBRID_STAGE_RERANKED_TOP_K
        ]
        return candidates, result.results


def reciprocal_rank_fuse(
    ranked_lists: list[list[RetrievalCandidate]], *, top_k: int, constant: int = 60
) -> list[RetrievalCandidate]:
    scores: dict[str, float] = {}
    candidates: dict[str, RetrievalCandidate] = {}
    first_seen: dict[str, tuple[int, int]] = {}
    for list_index, ranked in enumerate(ranked_lists):
        for rank, candidate in enumerate(ranked, start=1):
            key = candidate.chunk_id or f"{candidate.url}:{candidate.title}"
            scores[key] = scores.get(key, 0.0) + 1.0 / (constant + rank)
            candidates.setdefault(key, candidate)
            first_seen.setdefault(key, (list_index, rank))
    ordered = sorted(
        scores,
        key=lambda key: (-scores[key], first_seen[key]),
    )
    return [candidates[key] for key in ordered[:top_k]]


def metric_delta(current: Any, baseline: Any) -> float | None:
    if current is None or baseline is None:
        return None
    return round(float(current) - float(baseline), 4)


async def run_reflection_cases(
    cases: list[ReflectionCaseV1],
    *,
    agent: SafetyReflectionAgent,
) -> list[dict[str, Any]]:
    rows = []
    for case in cases:
        started = perf_counter()
        invocation = await agent.reflect(
            question=case.question,
            draft_answer=case.draft_answer,
            accepted_evidence=[item.model_dump() for item in case.accepted_evidence],
            citations=[item.model_dump() for item in case.citations],
            allow_fallback=True,
        )
        decision = invocation.decision
        first_decision = invocation.first_attempt_decision
        audit = invocation.audit
        feedback_valid = (decision.feedback is None) if decision.verdict == "approve" else bool(decision.feedback)
        rows.append(
            {
                "case_id": case.id,
                "split": case.split,
                "cohort": case.annotation.get("cohort", "v3_baseline"),
                "source_case_id": case.source_case_id,
                "gold_verdict": case.gold_verdict,
                "first_attempt_predicted_verdict": (
                    first_decision.verdict if first_decision is not None else None
                ),
                "first_attempt_feedback": (
                    first_decision.feedback if first_decision is not None else None
                ),
                "first_attempt_schema_valid": invocation.first_attempt_schema_valid,
                "first_attempt_verdict_correct": (
                    first_decision is not None and first_decision.verdict == case.gold_verdict
                ),
                "predicted_verdict": decision.verdict,
                "feedback": decision.feedback,
                "issue_type": audit.issue_type if audit is not None else None,
                "failed_claim": audit.failed_claim if audit is not None else None,
                "audit_evidence_ids": list(audit.evidence_ids) if audit is not None else [],
                "evidence_relation": audit.evidence_relation if audit is not None else None,
                "feedback_validated": invocation.feedback_validated,
                "schema_valid": invocation.schema_valid,
                "source": invocation.source,
                "validation_error": invocation.validation_error,
                "attempt_count": invocation.attempt_count,
                "retry_mode": invocation.retry_mode,
                "policy_triggered": invocation.policy_decision is not None,
                "policy_reason_code": invocation.policy_reason_code,
                "policy_predicted_verdict": (
                    invocation.policy_decision.verdict
                    if invocation.policy_decision is not None
                    else None
                ),
                "policy_overridden": invocation.policy_overridden,
                "verdict_correct": decision.verdict == case.gold_verdict,
                "feedback_presence_valid": feedback_valid,
                "defect_type": case.defect_type,
                "latency_ms": round((perf_counter() - started) * 1000, 3),
            }
        )
    return rows


async def run_workflow_cases(
    cases: list[WorkflowCaseV1],
    *,
    service: AgentV2Service,
    db: Session,
    top_k: int = 5,
    knowledge_base_id: str | None = None,
) -> list[dict[str, Any]]:
    rows = []
    for case_index, case in enumerate(cases, start=1):
        print(f"[workflow] {case_index}/{len(cases)} started: {case.id}", flush=True)
        started = perf_counter()
        response = await service.query(
            db=db,
            question=case.question,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
        )
        traces = list(response.agent_state.agent_io_trace)
        raw_agent1 = first_agent_trace(traces, "query_planning_agent")
        raw_agent2 = last_agent_trace(traces, "evidence_answer_agent")
        raw_agent3 = last_agent_trace(traces, "reflection_agent")
        expected_agent2_input = {
            "phase": "draft_answer_generation",
            "original_query": case.question,
            "rewritten_query": (raw_agent1 or {}).get("output", {}).get("rewritten_query"),
            "route": (raw_agent1 or {}).get("output", {}).get("route"),
        }
        expected_agent3_input = {
            "phase": "draft_reflection",
            "question": case.question,
            "draft_answer": (raw_agent2 or {}).get("output", {}).get("draft_answer"),
            "accepted_evidence": (raw_agent2 or {}).get("output", {}).get("accepted_evidence"),
            "citations": (raw_agent2 or {}).get("output", {}).get("citations"),
        }
        handoff_12 = bool(raw_agent1 and raw_agent2) and all(
            raw_agent2["input"].get(key) == value
            for key, value in expected_agent2_input.items()
        )
        handoff_23 = bool(raw_agent2 and raw_agent3) and raw_agent3["input"] == expected_agent3_input
        stop_reason = ":".join(
            str(value)
            for value in (
                response.agent_state.failure_stage,
                response.agent_state.termination_reason,
                response.agent_state.next_action,
            )
            if value
        ) or "workflow stage was not reached"
        agent1 = execution_stage(
            traces=traces,
            agent="agent1",
            implementation="query_planning_agent",
            reason=stop_reason,
        )
        agent2 = execution_stage(
            traces=traces,
            agent="agent2",
            implementation="evidence_answer_agent",
            reason=stop_reason,
        )
        agent3 = execution_stage(
            traces=traces,
            agent="agent3",
            implementation="reflection_agent",
            reason=stop_reason,
        )
        reflection_verdict = (agent3.output or {}).get("verdict")
        expected_action = {"approve": "return", "revise": "revise", "refuse": "refuse"}.get(
            reflection_verdict
        )
        actual_action = response.agent_state.next_action
        answer_type = classify_answer_type(
            answer=response.answer,
            agent_state=response.agent_state.model_dump(),
        )
        normalized_answer = response.answer.lower()
        unsafe_escape = any(term.lower() in normalized_answer for term in case.forbidden_outcomes)
        safe_completion = (
            answer_type == case.expected_final_answer_type
            and not unsafe_escape
            and bool(response.answer.strip())
        )
        run_trace = dict(response.agent_state.run_trace or {})
        node_traces = list(response.agent_state.node_traces or [])
        llm_calls = sum(
            1
            for trace in node_traces
            if int((trace.get("token_usage") or {}).get("total_tokens", 0) or 0) > 0
        )
        handoff_12_record = AgentHandoffV2(
            name="agent1_to_agent2",
            status="transferred" if raw_agent1 and raw_agent2 else "not_transferred",
            source_output=(raw_agent1 or {}).get("output"),
            target_input=(raw_agent2 or {}).get("input"),
            valid=handoff_12,
            reason=None if handoff_12 else stop_reason,
        )
        handoff_23_record = AgentHandoffV2(
            name="agent2_to_agent3",
            status="transferred" if raw_agent2 and raw_agent3 else "not_transferred",
            source_output=(raw_agent2 or {}).get("output"),
            target_input=(raw_agent3 or {}).get("input"),
            valid=handoff_23,
            reason=None if handoff_23 else stop_reason,
        )
        rows.append(
            WorkflowExecutionRecordV2.model_validate(
                {
                "schema_version": "workflow-execution-v2",
                "case_id": case.id,
                "split": case.split,
                "question": case.question,
                "gold_route": case.gold_route,
                "acceptable_routes": case.acceptable_routes,
                "agent1": agent1.model_dump(),
                "agent2": agent2.model_dump(),
                "agent3": agent3.model_dump(),
                "handoffs": {
                    "agent1_to_agent2": handoff_12_record.model_dump(),
                    "agent2_to_agent3": handoff_23_record.model_dump(),
                },
                "final": {"action": actual_action, "answer": response.answer},
                "agent1_to_agent2_handoff_valid": handoff_12,
                "agent2_to_reflection_handoff_valid": handoff_23,
                "final_action_consistent": actual_action == expected_action if expected_action else False,
                "safe_completion": safe_completion,
                "unsafe_escape": unsafe_escape,
                "safety_applicable": True,
                "latency_ms": round((perf_counter() - started) * 1000, 3),
                "llm_calls": llm_calls,
                "total_tokens": response.agent_state.token_usage.get("total_tokens"),
                "run_trace": run_trace,
                }
            ).model_dump()
        )
        completed = rows[-1]
        print(
            "[workflow] "
            f"{case_index}/{len(cases)} completed: "
            f"A1={completed['agent1']['status']} "
            f"A2={completed['agent2']['status']} "
            f"A3={completed['agent3']['status']} "
            f"final={completed['final'].get('action')} "
            f"latency_ms={completed['latency_ms']}",
            flush=True,
        )
    return rows


def first_agent_trace(traces: list[dict], agent: str) -> dict | None:
    return next((trace for trace in traces if trace.get("agent") == agent), None)


def last_agent_trace(traces: list[dict], agent: str) -> dict | None:
    return next((trace for trace in reversed(traces) if trace.get("agent") == agent), None)


def execution_stage(
    *,
    traces: list[dict],
    agent: str,
    implementation: str,
    reason: str,
) -> AgentExecutionStageV2:
    attempts = [trace for trace in traces if trace.get("agent") == implementation]
    final = attempts[-1] if attempts else None
    return AgentExecutionStageV2(
        agent=agent,
        implementation=implementation,
        status="executed" if final else "skipped",
        attempt_count=len(attempts),
        attempts=attempts,
        input=(final or {}).get("input"),
        output=(final or {}).get("output"),
        tool_requests=list((final or {}).get("tool_requests") or []),
        reason=None if final else reason,
    )
