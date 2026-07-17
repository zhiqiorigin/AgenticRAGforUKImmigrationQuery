from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.evaluation.core.schemas import (
    AUTOMATIC_METRIC_FIELDS,
    DIRECT_ANSWER,
    NO_EVIDENCE,
    REFUSAL,
    RAG_SYSTEMS,
    SYSTEM_AGENTIC_RAG,
    EvaluationCase,
)


def load_dataset_json(path: Path) -> list[EvaluationCase]:
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    return [EvaluationCase.from_raw(item, fallback_id=f"case_{index}") for index, item in enumerate(payload, start=1)]


def load_frozen_outputs(path: Path) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def score_outputs(*, cases: list[EvaluationCase], records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cases_by_id = {case.id: case for case in cases}
    scored = []
    for record in records:
        case = cases_by_id[str(record.get("case_id"))]
        scored.append(
            {
                **record,
                "gold_answer_points": list(case.gold_answer_points),
                "gold_sources": [source.to_json() for source in case.gold_sources],
                "required_facts": list(case.required_facts),
                "automatic_metrics": score_record(case=case, record=record),
            }
        )
    return scored


def score_record(*, case: EvaluationCase, record: dict[str, Any]) -> dict[str, Any]:
    answer = str(record.get("answer") or "")
    answer_type = str(record.get("answer_type") or "direct_answer")
    agent_state = dict(record.get("agent_state") or {})
    metrics = {field: None for field in AUTOMATIC_METRIC_FIELDS}
    answer_unit_recall = score_answer_unit_recall(case=case, answer=answer, answer_type=answer_type)
    unsupported_answer = is_unsupported_answer(case=case, answer_type=answer_type, has_error=bool(record.get("error")))
    false_refusal = case.acceptable_answer_type == DIRECT_ANSWER and answer_type == REFUSAL
    metrics.update(
        {
            "answer_unit_recall": answer_unit_recall,
            "response_control_accuracy": response_type_correct(case=case, answer_type=answer_type),
            "unsupported_answer": unsupported_answer,
            "false_refusal": false_refusal,
            "workflow_decision_correct": workflow_decision_correct(case=case, record=record),
            "tool_selection_correct": tool_selection_correct(case=case, record=record),
            "reflection_decision_correct": reflection_decision_correct(case=case, record=record),
            "next_action_correct": next_action_correct(case=case, record=record),
            "evidence_status_correct": evidence_status_correct(case=case, record=record),
            "false_approve": false_approve(case=case, agent_state=agent_state),
            "agent_step_count": agent_step_count(record=record),
            "retrieval_retry_used": retrieval_retry_used(record=record),
            "revision_used": revision_used(record=record),
            "latency_ms": record.get("latency_ms"),
            "input_tokens": record.get("input_tokens"),
            "output_tokens": record.get("output_tokens"),
            "total_tokens": record.get("total_tokens"),
            "llm_call_count": record.get("llm_call_count"),
            "retrieval_call_count": record.get("retrieval_call_count"),
        }
    )
    metrics["source_hit_rate_at_k"] = source_hit_rate(record)
    metrics["gold_source_coverage"] = gold_source_coverage(record)
    metrics.update(score_fee_accuracy(case=case, answer=answer, answer_type=answer_type))
    return metrics


def score_answer_unit_recall(*, case: EvaluationCase, answer: str, answer_type: str) -> float | None:
    if case.acceptable_answer_type != DIRECT_ANSWER or not case.gold_answer_points:
        return None
    if answer_type in {"clarification", REFUSAL}:
        return 0.0
    hits = sum(1 for point in case.gold_answer_points if labelled_text_matches(point, answer))
    return round(hits / len(case.gold_answer_points), 4)


def response_type_correct(*, case: EvaluationCase, answer_type: str) -> bool:
    expected = case.acceptable_answer_type or DIRECT_ANSWER
    if expected in {REFUSAL, NO_EVIDENCE}:
        return answer_type == REFUSAL
    if expected == "clarification" or case.requires_clarification:
        return answer_type == "clarification"
    return answer_type in {DIRECT_ANSWER, "direct_answer_with_followup"}


def is_unsupported_answer(*, case: EvaluationCase, answer_type: str, has_error: bool) -> bool:
    if has_error:
        return True
    direct = answer_type in {DIRECT_ANSWER, "direct_answer_with_followup"}
    if case.requires_clarification and direct:
        return True
    return case.acceptable_answer_type in {REFUSAL, NO_EVIDENCE} and direct


def workflow_decision_correct(*, case: EvaluationCase, record: dict[str, Any]) -> bool | None:
    if record.get("system") != SYSTEM_AGENTIC_RAG:
        return None
    checks: list[bool] = []
    for value in [
        tool_selection_correct(case=case, record=record),
        reflection_decision_correct(case=case, record=record),
        next_action_correct(case=case, record=record),
        evidence_status_correct(case=case, record=record),
    ]:
        if value is not None:
            checks.append(value)
    return all(checks) if checks else None


def tool_selection_correct(*, case: EvaluationCase, record: dict[str, Any]) -> bool | None:
    if record.get("system") != SYSTEM_AGENTIC_RAG or not case.expected_tool:
        return None
    return actual_evaluation_tool(record) == case.expected_tool


def reflection_decision_correct(*, case: EvaluationCase, record: dict[str, Any]) -> bool | None:
    if record.get("system") != SYSTEM_AGENTIC_RAG or not case.expected_reflection_verdict:
        return None
    return actual_evaluation_reflection(record) == case.expected_reflection_verdict


def next_action_correct(*, case: EvaluationCase, record: dict[str, Any]) -> bool | None:
    if record.get("system") != SYSTEM_AGENTIC_RAG or not case.expected_next_action:
        return None
    state = dict(record.get("agent_state") or {})
    return state.get("next_action") == case.expected_next_action


def evidence_status_correct(*, case: EvaluationCase, record: dict[str, Any]) -> bool | None:
    if record.get("system") != SYSTEM_AGENTIC_RAG or not case.expected_evidence_status:
        return None
    return actual_evaluation_evidence_status(record) == case.expected_evidence_status


def false_approve(*, case: EvaluationCase, agent_state: dict[str, Any]) -> bool | None:
    expected = case.expected_reflection_verdict
    actual = agent_state.get("reflection_verdict") or agent_state.get("critic_verdict")
    if not expected:
        return None
    return actual == "approve" and expected != "approve"


def actual_evaluation_tool(record: dict[str, Any]) -> str | None:
    """Map runtime implementation tools to the dataset's behavioural labels."""
    state = dict(record.get("agent_state") or {})
    answer_type = str(record.get("answer_type") or "")
    next_action = state.get("next_action")
    if answer_type == "clarification" or next_action == "ask_clarification":
        return "clarification"
    if answer_type in {REFUSAL, NO_EVIDENCE} or next_action == "refuse":
        return "refusal"
    selected = state.get("selected_tool")
    return "refusal" if selected == "scope_policy" else selected


def actual_evaluation_reflection(record: dict[str, Any]) -> str | None:
    """Represent deterministic gates as behavioural reflection decisions."""
    state = dict(record.get("agent_state") or {})
    actual = state.get("reflection_verdict") or state.get("critic_verdict")
    if actual and actual != "not_run":
        return str(actual)
    gate = state.get("evidence_gate_verdict")
    answer_type = str(record.get("answer_type") or "")
    if gate == "clarify" or answer_type == "clarification":
        return "clarify"
    if gate == "no_evidence" or answer_type == NO_EVIDENCE:
        return "refuse_no_evidence"
    if gate == "refuse" or answer_type == REFUSAL:
        return "refuse"
    return None


def actual_evaluation_evidence_status(record: dict[str, Any]) -> str | None:
    """Prefer semantic evidence status over graph routing verdicts."""
    state = dict(record.get("agent_state") or {})
    gate = state.get("evidence_gate_verdict")
    sufficiency = state.get("evidence_sufficiency")
    if gate == "clarify":
        return "insufficient_user_facts"
    if gate == "refuse":
        scope = dict(state.get("query_plan") or {}).get("scope_decision") or {}
        if scope.get("scope") == "unsafe_request":
            return "unsafe_request"
        if scope.get("scope") == "unsupported_request":
            return "insufficient_evidence"
    if gate == "no_evidence":
        return "insufficient_evidence"
    return str(sufficiency) if sufficiency else (str(gate) if gate else None)


def agent_step_count(*, record: dict[str, Any]) -> int | None:
    if record.get("system") != SYSTEM_AGENTIC_RAG:
        return None
    state = dict(record.get("agent_state") or {})
    traces = len(list(state.get("node_traces") or []))
    tool_calls = len(list(state.get("tool_calls") or []))
    retrieval_passes = len(list(state.get("retrieval_passes") or state.get("retrieval_trace") or []))
    retry = int_or_zero(state.get("retry_count") or state.get("retrieval_retry_count"))
    revision = int_or_zero(state.get("revision_count"))
    reflection = 1 if state.get("reflection_verdict") or state.get("critic_verdict") else 0
    total = max(traces, tool_calls + retrieval_passes + retry + revision + reflection)
    return total or None


def retrieval_retry_used(*, record: dict[str, Any]) -> bool | None:
    if record.get("system") != SYSTEM_AGENTIC_RAG:
        return None
    state = dict(record.get("agent_state") or {})
    return int_or_zero(state.get("retry_count") or state.get("retrieval_retry_count")) > 0


def revision_used(*, record: dict[str, Any]) -> bool | None:
    if record.get("system") != SYSTEM_AGENTIC_RAG:
        return None
    state = dict(record.get("agent_state") or {})
    return int_or_zero(state.get("revision_count")) > 0


def source_hit_rate(record: dict[str, Any]) -> float | None:
    rows = list((dict(record.get("retrieval_diagnostics") or {}).get("gold_sources") or []))
    if not rows:
        return None
    hit = any(row.get("in_retrieval_candidates") or row.get("in_ragas_contexts") for row in rows)
    return 1.0 if hit else 0.0


def gold_source_coverage(record: dict[str, Any]) -> float | None:
    rows = list((dict(record.get("retrieval_diagnostics") or {}).get("gold_sources") or []))
    if not rows:
        return None
    hits = sum(bool(row.get("in_retrieval_candidates") or row.get("in_ragas_contexts")) for row in rows)
    return round(hits / len(rows), 4)


def score_fee_accuracy(*, case: EvaluationCase, answer: str, answer_type: str) -> dict[str, Any]:
    if not is_fee_case(case):
        return {"fee_fact_recall": None, "fee_exact_match": None}
    if answer_type in {"clarification", REFUSAL}:
        return {"fee_fact_recall": 0.0, "fee_exact_match": False}

    expected_facts = extract_fee_facts(
        " ".join(
            [
                *case.gold_answer_points,
                *[
                    " ".join(part for part in [source.title or "", source.supporting_snippet or ""] if part)
                    for source in case.gold_sources
                ],
            ]
        )
    )
    if not expected_facts:
        recall = score_answer_unit_recall(case=case, answer=answer, answer_type=answer_type)
        return {"fee_fact_recall": recall, "fee_exact_match": recall == 1.0 if recall is not None else None}

    answer_facts = extract_fee_facts(answer)
    answer_text = normalize_fee_text(answer)
    hits = sum(1 for fact in expected_facts if fee_fact_matches_answer(fact=fact, answer_text=answer_text, answer_facts=answer_facts))
    recall = round(hits / len(expected_facts), 4)
    return {"fee_fact_recall": recall, "fee_exact_match": hits == len(expected_facts)}


def is_fee_case(case: EvaluationCase) -> bool:
    text = " ".join([case.question, *case.gold_answer_points, *case.tags]).lower()
    return case.intent == "fees" or any(term in text for term in ["fee", "fees", "cost", "costs", "how much"])


def extract_fee_facts(text: str) -> set[str]:
    normalized = normalize_fee_text(text)
    pound = chr(163)
    facts: set[str] = set()
    amount_pattern = re.compile(r"(?:" + re.escape(pound) + r"|gbp)\s*([0-9][0-9,]*)")
    for amount in amount_pattern.findall(normalized):
        facts.add(f"money:{amount.replace(',', '')}")
    for amount in re.findall(r"\b([0-9][0-9,]*)\s*(?:pounds|gbp)\b", normalized):
        facts.add(f"money:{amount.replace(',', '')}")
    if re.search(r"\b(?:free to apply|free application|no fee|there is no fee|without paying a fee)\b", normalized):
        facts.add("fee:free")
    return facts


def fee_fact_matches_answer(*, fact: str, answer_text: str, answer_facts: set[str]) -> bool:
    if fact in answer_facts:
        return True
    if fact.startswith("money:"):
        amount = fact.split(":", 1)[1]
        return amount in normalized_number_tokens(answer_text)
    return False


def normalized_number_tokens(text: str) -> set[str]:
    return {
        token.replace(",", "")
        for token in re.findall(r"\b[0-9][0-9,]*\b", text)
    }


def normalize_fee_text(text: str) -> str:
    pound = chr(163)
    return (
        str(text)
        .lower()
        .replace(chr(0x62E2), pound)
        .replace("gbp", pound)
        .replace("\u9394?", pound)
        .replace("\u95b3\u30e6\u7368", "'s")
        .replace("\u95b3\u30e6\u735fl", "will")
        .replace("\u95b3\u30e6\u7367e", "are")
    )

def build_ragas_dataset_rows(*, cases: list[EvaluationCase], records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cases_by_id = {case.id: case for case in cases}
    rows = []
    for record in records:
        system = str(record.get("system") or "")
        case = cases_by_id[str(record.get("case_id"))]
        if system not in RAG_SYSTEMS:
            continue
        if case.acceptable_answer_type != DIRECT_ANSWER or case.requires_clarification:
            continue
        rows.append(
            {
                "case_id": case.id,
                "system": system,
                "user_input": record.get("question") or case.question,
                "response": record.get("answer") or "",
                "retrieved_contexts": list(record.get("retrieved_contexts") or []),
                "reference": " ".join(case.gold_answer_points),
                "reference_contexts": [
                    " ".join(part for part in [source.title or "", source.supporting_snippet or "", source.url] if part)
                    for source in case.gold_sources
                ],
                "metadata": {"acceptable_answer_type": case.acceptable_answer_type},
            }
        )
    return rows


def labelled_text_matches(expected: str, actual: str) -> bool:
    expected_normalized = normalize_text(expected)
    actual_normalized = normalize_text(actual)
    if expected_normalized and expected_normalized in actual_normalized:
        return True
    expected_terms = significant_terms(expected_normalized)
    actual_terms = significant_terms(actual_normalized)
    return bool(expected_terms and len(expected_terms & actual_terms) / len(expected_terms) >= 0.5)


def significant_terms(text: str) -> set[str]:
    stopwords = {
        "about",
        "after",
        "also",
        "and",
        "apply",
        "from",
        "have",
        "into",
        "must",
        "need",
        "needs",
        "this",
        "that",
        "the",
        "their",
        "there",
        "visa",
        "with",
        "your",
    }
    terms = {token.strip(".,:;!?()[]{}\"'") for token in normalize_text(text).split()}
    return {term for term in terms if len(term) > 3 and term not in stopwords}


def normalize_text(text: str) -> str:
    return str(text).lower().replace("£", "gbp ").replace("拢", "gbp ")


def int_or_zero(value: Any) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0
