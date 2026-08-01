from __future__ import annotations

import json
import re
from decimal import Decimal, InvalidOperation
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
                "objective_answer_type": case.objective_answer_type,
                "gold_answer": case.gold_answer,
                "acceptable_answers": list(case.acceptable_answers),
                "options": dict(case.objective_options),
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
    metrics["gold_source_accepted_hit_rate"] = gold_source_accepted_hit_rate(record)
    metrics.update(
        score_objective_accuracy(
            case=case,
            answer=answer,
            predicted_answer=record.get("objective_predicted_answer"),
            response_format_valid=record.get("objective_response_format_valid"),
        )
    )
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


def gold_source_accepted_hit_rate(record: dict[str, Any]) -> float | None:
    """Return whether generation accepted at least one gold-source candidate."""
    rows = list((dict(record.get("retrieval_diagnostics") or {}).get("gold_sources") or []))
    if not rows:
        return None
    return 1.0 if any(row.get("accepted") for row in rows) else 0.0


def score_objective_accuracy(
    *,
    case: EvaluationCase,
    answer: str,
    predicted_answer: str | None = None,
    response_format_valid: bool | None = None,
) -> dict[str, Any]:
    if not case.objective_answer_type or not case.gold_answer:
        return {
            "objective_predicted_answer": None,
            "objective_answer_correct": None,
            "objective_response_valid": None,
            "objective_response_format_valid": None,
        }
    predicted = predicted_answer or extract_objective_answer(
        answer=answer,
        answer_type=case.objective_answer_type,
        options=case.objective_options,
    )
    accepted = [case.gold_answer, *case.acceptable_answers]
    correct = predicted is not None and any(
        objective_answers_equal(
            predicted,
            expected,
            answer_type=case.objective_answer_type,
        )
        for expected in accepted
    )
    return {
        "objective_predicted_answer": predicted,
        "objective_answer_correct": correct,
        "objective_response_valid": predicted is not None,
        "objective_response_format_valid": (
            response_format_valid
            if response_format_valid is not None
            else objective_response_format_valid(
                answer=answer,
                answer_type=case.objective_answer_type,
                options=case.objective_options,
            )
        ),
    }


def objective_response_format_valid(
    *,
    answer: str,
    answer_type: str,
    options: dict[str, str],
) -> bool:
    """Return whether the raw model output obeys the strict evaluation contract."""
    text = str(answer).strip()
    if answer_type == "choice":
        return text in options
    if answer_type == "number":
        return re.fullmatch(r"[-+]?\d[\d,]*(?:\.\d+)?", text) is not None
    if answer_type == "boolean":
        return text in {"Yes", "No"}
    if answer_type == "short_text":
        return bool(text) and "\n" not in text
    return False


def extract_objective_answer(
    *,
    answer: str,
    answer_type: str,
    options: dict[str, str],
) -> str | None:
    if answer_type == "choice":
        return extract_objective_option(answer=answer, options=options)
    if answer_type == "number":
        # Numeric citation markers are presentation metadata, not factual candidates.
        # Other numbers remain visible so competing values still make the response invalid.
        answer_without_citation_markers = re.sub(r"\[\s*\d+\s*\]", "", str(answer))
        numbers = {
            normalize_objective_number(item)
            for item in re.findall(
                r"(?<![A-Za-z])[-+]?\d[\d,]*(?:\.\d+)?",
                answer_without_citation_markers,
            )
        }
        numbers.discard(None)
        return str(next(iter(numbers))) if len(numbers) == 1 else None
    if answer_type == "boolean":
        tokens = set(re.findall(r"\b(?:yes|no|true|false)\b", str(answer).lower()))
        normalized = {"yes" if token in {"yes", "true"} else "no" for token in tokens}
        return next(iter(normalized)) if len(normalized) == 1 else None
    if answer_type == "short_text":
        normalized = normalize_objective_text(answer)
        return normalized or None
    return None


def objective_answers_equal(predicted: str, expected: str, *, answer_type: str) -> bool:
    if answer_type == "number":
        return normalize_objective_number(predicted) == normalize_objective_number(expected)
    if answer_type == "boolean":
        aliases = {"true": "yes", "false": "no"}
        return aliases.get(predicted.lower(), predicted.lower()) == aliases.get(
            expected.lower(), expected.lower()
        )
    return normalize_objective_text(predicted) == normalize_objective_text(expected)


def normalize_objective_number(value: str) -> Decimal | None:
    try:
        return Decimal(str(value).replace(",", "").strip())
    except InvalidOperation:
        return None


def extract_objective_option(*, answer: str, options: dict[str, str]) -> str | None:
    """Extract one unambiguous A-D selection without an LLM judge."""

    text = str(answer).strip()
    matches: set[str] = set()
    patterns = (
        r"^\s*\(?([A-D])\)?(?:\s*[.):-]|\s*$|\s*\r?\n)",
        r"\b(?:answer|option|choice)\s*(?:(?:is\s*:?)|:)\s*\(?([A-D])\)?\b",
        r"\bfinal\s+answer\s*(?:(?:is\s*:?)|:)\s*\(?([A-D])\)?\b",
    )
    for pattern in patterns:
        matches.update(re.findall(pattern, text, flags=re.IGNORECASE))
    if len(matches) == 1:
        return next(iter(matches)).upper()
    if matches:
        return None

    normalized_answer = normalize_objective_text(text)
    text_matches = [
        label
        for label, option_text in options.items()
        if normalized_answer == normalize_objective_text(option_text)
    ]
    if len(text_matches) == 1:
        return text_matches[0]

    # Some systems ignore the single-label instruction but lead with the selected
    # option value. Map only the first logical answer segment so later citations,
    # dates, or caveats cannot accidentally match a distractor.
    first_segment = re.split(r"\r?\n|(?<=[.!?])\s+", text, maxsplit=1)[0]
    first_without_citations = re.sub(r"\[\s*\d+\s*\]", "", first_segment)
    numeric_candidates: set[str] = set()
    first_numbers = {
        normalize_objective_number(item)
        for item in re.findall(
            r"(?<![A-Za-z])[-+]?\d[\d,]*(?:\.\d+)?",
            first_without_citations,
        )
    }
    first_numbers.discard(None)
    for label, option_text in options.items():
        option_number = normalize_objective_number(option_text)
        if option_number is not None and option_number in first_numbers:
            numeric_candidates.add(label)
    if len(numeric_candidates) == 1:
        return next(iter(numeric_candidates))
    if numeric_candidates:
        return None

    # A verbose model may quote evidence before or after its answer. If the
    # entire response contains exactly one of the numeric option values, that
    # mapping is still deterministic. Multiple matching values remain invalid.
    without_citations = re.sub(r"\[\s*\d+\s*\]", "", text)
    all_numbers = {
        normalize_objective_number(item)
        for item in re.findall(
            r"(?<![A-Za-z])[-+]?\d[\d,]*(?:\.\d+)?",
            without_citations,
        )
    }
    all_numbers.discard(None)
    all_numeric_candidates = {
        label
        for label, option_text in options.items()
        if (option_number := normalize_objective_number(option_text)) is not None
        and option_number in all_numbers
    }
    if len(all_numeric_candidates) == 1:
        return next(iter(all_numeric_candidates))
    if all_numeric_candidates:
        return None

    normalized_first = normalize_objective_text(first_without_citations)
    leading_text_candidates = {
        label
        for label, option_text in options.items()
        if normalized_first == normalize_objective_text(option_text)
        or normalized_first.startswith(f"{normalize_objective_text(option_text)} ")
    }
    return next(iter(leading_text_candidates)) if len(leading_text_candidates) == 1 else None


def normalize_objective_text(value: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9£]+", " ", str(value).lower()).split())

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
