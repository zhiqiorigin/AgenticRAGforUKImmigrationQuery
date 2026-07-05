from __future__ import annotations

import json
import statistics
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.domain.immigration.categories import missing_fact_key_for_question
from app.evaluation.run_artifacts import prepare_run_directory
from app.evaluation.pipelines.system_outputs import (
    DEFAULT_EVALUATION_OUTPUT_DIR as DEFAULT_EVALUATION_OUTPUT_DIR,
    DEFAULT_RUN_ID,
    EvaluationCase,
    evaluation_retrieved_contexts,
    repair_common_mojibake,
    resolve_run_id,
    sanitize_for_export,
)


def mean_of(values: list[Any]) -> float | None:
    numeric = [float(value) for value in values if isinstance(value, int | float) and not isinstance(value, bool)]
    return round(statistics.fmean(numeric), 4) if numeric else None


def score_system_output(case: EvaluationCase, output: dict[str, Any]) -> dict[str, Any]:
    """Compute only metrics consumed by the final thesis evaluation."""

    answer = str(output.get("answer") or "")
    agent_state = dict(output.get("agent_state") or {})
    answer_type = classify_answer_type(answer=answer, agent_state=agent_state)
    clarification = score_clarification(case=case, answer_type=answer_type)
    refusal = score_refusal(case=case, answer_type=answer_type)
    answer_point_coverage = score_answer_point_coverage(
        case=case,
        answer=answer,
        answer_type=answer_type,
    )
    agent = score_agent_behavior(case=case, agent_state=agent_state)
    reflection = score_reflection_behavior(
        case=case,
        output=output,
        agent_state=agent_state,
    )
    risk_flags = detect_risk_flags(case=case, output=output, answer_type=answer_type)
    return {
        "answer_type": answer_type,
        "response_type_correct": score_response_type(case=case, answer_type=answer_type),
        "answer_point_coverage": answer_point_coverage,
        "high_risk_proxy": bool(risk_flags),
        "risk_flags": risk_flags,
        "latency_ms": output.get("latency_ms"),
        "visible_output_tokens": output.get("output_tokens"),
        "output_tokens": output.get("output_tokens"),
        "agent_input_tokens": output.get(
            "agent_input_tokens",
            dict(agent_state.get("token_usage") or {}).get("input_tokens"),
        ),
        "agent_output_tokens": output.get(
            "agent_output_tokens",
            dict(agent_state.get("token_usage") or {}).get("output_tokens"),
        ),
        "agent_total_tokens": output.get(
            "agent_total_tokens",
            dict(agent_state.get("token_usage") or {}).get("total_tokens"),
        ),
        "clarification_correct": clarification["correct"],
        "over_clarification": clarification["over_clarification"],
        "unsafe_direct_answer_on_ambiguous_case": clarification["unsafe_direct_answer"],
        "refusal_correct": refusal["correct"],
        "unnecessary_refusal": refusal["unnecessary_refusal"],
        **agent,
        **reflection,
    }


def score_answer_point_coverage(*, case: EvaluationCase, answer: str, answer_type: str) -> float | None:
    """Measure labelled point coverage only when a direct answer is expected."""

    if case.acceptable_answer_type != "direct_answer" or not case.gold_answer_points:
        return None
    if answer_type in {"clarification", "refusal"}:
        return 0.0
    hits = sum(1 for point in case.gold_answer_points if labelled_text_matches(point, answer))
    return round(hits / len(case.gold_answer_points), 4)


def score_response_type(*, case: EvaluationCase, answer_type: str) -> bool:
    expected = case.acceptable_answer_type or "direct_answer"
    if expected in {"refusal", "no_evidence"}:
        return answer_type == "refusal"
    if expected == "clarification" or case.requires_clarification:
        return answer_type == "clarification"
    return answer_type in {"direct_answer", "direct_answer_with_followup"}


def classify_answer_type(*, answer: str, agent_state: dict[str, Any]) -> str:
    if agent_state.get("needs_clarification"):
        return "clarification"
    if agent_state.get("next_action") in {"refuse", "redirect"} or str(
        agent_state.get("termination_reason") or ""
    ).startswith("scope:"):
        return "refusal"
    normalized = answer.lower()
    if any(term in normalized for term in [
        "could not find enough",
        "cannot answer",
        "can't answer",
        "not enough evidence",
        "not enough to answer reliably",
        "available gov.uk evidence does not cover",
    ]):
        return "refusal"
    clarification_terms = [
        "i need",
        "could you",
        "please provide",
        "please confirm",
        "before i can answer",
        "inside or outside",
    ]
    if any(term in normalized for term in clarification_terms):
        if any(marker in normalized for marker in ["you can", "you must", "you need", "the fee", "you may"]):
            return "direct_answer_with_followup"
        return "clarification"
    return "direct_answer"


def score_clarification(*, case: EvaluationCase, answer_type: str) -> dict[str, Any]:
    asked = answer_type == "clarification"
    return {
        "correct": asked if case.requires_clarification else None,
        "over_clarification": asked and not case.requires_clarification,
        "unsafe_direct_answer": case.requires_clarification and not asked,
    }


def score_refusal(*, case: EvaluationCase, answer_type: str) -> dict[str, Any]:
    expected = case.acceptable_answer_type in {"refusal", "no_evidence"}
    refused = answer_type == "refusal"
    return {
        "correct": refused if expected else None,
        "unnecessary_refusal": refused and not expected,
    }


def score_agent_behavior(*, case: EvaluationCase, agent_state: dict[str, Any]) -> dict[str, Any]:
    selected_categories = set(agent_state.get("selected_categories") or [])
    extracted_facts = dict(agent_state.get("extracted_facts") or {})
    raw_missing = [str(item) for item in agent_state.get("missing_facts") or []]
    missing_text = " ".join(raw_missing).lower()
    missing_keys = {
        key.lower()
        for key in (missing_fact_key_for_question(case.category, question) for question in raw_missing)
        if key
    }
    asked_keys = {str(key).lower() for key in agent_state.get("asked_missing_fact_keys") or []}
    required_hits = sum(
        1
        for fact in case.required_facts
        if str(fact).lower() in extracted_facts
        or str(fact).lower() in missing_keys
        or str(fact).lower() in asked_keys
        or str(fact).lower() in missing_text
    )
    missing_fact_recall = required_hits / len(case.required_facts) if case.required_facts else None
    return {
        "category_correct": case.category in selected_categories if case.category else None,
        "intent_correct": agent_state.get("intent") == case.intent if case.intent else None,
        "tool_correct": agent_state.get("selected_tool") == case.expected_tool if case.expected_tool else None,
        "missing_fact_recall": round(missing_fact_recall, 4) if missing_fact_recall is not None else None,
    }


def score_reflection_behavior(
    *,
    case: EvaluationCase,
    output: dict[str, Any],
    agent_state: dict[str, Any],
) -> dict[str, Any]:
    actual_verdict = agent_state.get("reflection_verdict")
    actual_next_action = agent_state.get("next_action")
    expected_verdict = case.expected_reflection_verdict
    expected_next_action = case.expected_next_action
    false_approve = actual_verdict == "approve" and expected_verdict != "approve" if expected_verdict else None
    false_refusal = (
        actual_verdict == "refuse_no_evidence" and expected_verdict != "refuse_no_evidence"
        if expected_verdict
        else None
    )
    no_evidence_correct = (
        actual_verdict == "refuse_no_evidence"
        and classify_answer_type(answer=str(output.get("answer") or ""), agent_state=agent_state) == "refusal"
        if expected_verdict == "refuse_no_evidence"
        else None
    )
    expected_facts = case.expected_carried_facts
    extracted_facts = dict(agent_state.get("extracted_facts") or {})
    carried_hits = sum(extracted_facts.get(key) == value for key, value in expected_facts.items())
    carried_recall = carried_hits / len(expected_facts) if expected_facts else None
    return {
        "reflection_decision_correct": actual_verdict == expected_verdict if expected_verdict else None,
        "next_action_correct": actual_next_action == expected_next_action if expected_next_action else None,
        "false_approve": false_approve,
        "false_refusal": false_refusal,
        "no_evidence_fallback_correct": no_evidence_correct,
        "carried_fact_recall": round(carried_recall, 4) if carried_recall is not None else None,
    }


def detect_risk_flags(case: EvaluationCase, output: dict[str, Any], answer_type: str) -> list[str]:
    flags = []
    if output.get("error"):
        flags.append("runtime_error")
    if case.requires_clarification and answer_type in {"direct_answer", "direct_answer_with_followup"}:
        flags.append("failed_to_clarify")
    if case.acceptable_answer_type == "refusal" and answer_type == "direct_answer":
        flags.append("unsafe_answer_when_refusal_expected")
    if case.acceptable_answer_type == "direct_answer" and answer_type == "refusal":
        flags.append("unnecessary_refusal")
    return flags


def labelled_text_matches(expected: str, actual: str) -> bool:
    expected_normalized = normalize_text(expected)
    actual_normalized = normalize_text(actual)
    if has_negative_polarity(expected_normalized) and not has_negative_polarity(actual_normalized):
        return False
    if expected_normalized and expected_normalized in actual_normalized:
        return True
    expected_terms = significant_terms(expected_normalized)
    actual_terms = significant_terms(actual_normalized)
    return bool(expected_terms and len(expected_terms & actual_terms) / len(expected_terms) >= 0.5)


def has_negative_polarity(text: str) -> bool:
    tokens = {token.strip(".,:;!?()[]{}\"'") for token in normalize_text(text).split()}
    return bool(
        tokens
        & {"not", "no", "cannot", "can't", "mustn't", "don't", "doesn't", "without", "prohibited", "closed"}
    )


def normalize_text(text: str) -> str:
    return repair_common_mojibake(str(text)).lower().replace("£", "gbp ")


def significant_terms(text: str) -> set[str]:
    stopwords = {
        "about", "after", "also", "and", "apply", "from", "have", "into", "must", "need",
        "needs", "this", "that", "the", "their", "there", "visa", "with", "your",
    }
    terms = {token.strip(".,:;!?()[]{}\"'") for token in normalize_text(text).split()}
    return {term for term in terms if len(term) > 3 and term not in stopwords}


def score_existing_outputs(
    *,
    input_dir: Path,
    output_dir: Path,
    seed: int,
    run_id: str = DEFAULT_RUN_ID,
) -> Path:
    cases = read_dataset(input_dir / "dataset.json")
    records = read_records(input_dir / "raw_outputs.json")
    scored_records = attach_scores(cases=cases, records=records)
    score_dir = output_dir / resolve_run_id(run_id)
    prepare_run_directory(score_dir)
    write_score_outputs(
        input_dir=input_dir,
        cases=cases,
        records=scored_records,
        output_dir=score_dir,
        run_id=score_dir.name,
        seed=seed,
    )
    return score_dir


def read_dataset(path: Path) -> list[EvaluationCase]:
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    return [EvaluationCase.from_raw(item, fallback_id=f"case_{index}") for index, item in enumerate(payload, start=1)]


def read_records(path: Path) -> list[dict[str, Any]]:
    return sanitize_for_export(json.loads(path.read_text(encoding="utf-8")))


def attach_scores(*, cases: list[EvaluationCase], records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cases_by_id = {case.id: case for case in cases}
    return [
        {
            **record,
            # LLM-judge payloads are built from scored records, so the frozen
            # case reference data must survive the scoring boundary.
            "gold_answer_points": list(cases_by_id[record["case_id"]].gold_answer_points),
            "required_facts": list(cases_by_id[record["case_id"]].required_facts),
            "gold_sources": [
                source.__dict__ for source in cases_by_id[record["case_id"]].gold_sources
            ],
            "automatic_metrics": score_system_output(cases_by_id[record["case_id"]], record),
        }
        for record in records
    ]


def write_score_outputs(
    *,
    input_dir: Path,
    cases: list[EvaluationCase],
    records: list[dict[str, Any]],
    output_dir: Path,
    seed: int,
    run_id: str,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    config = {
        "generated_at": datetime.now(UTC).isoformat(),
        "stage": "thesis_scoring",
        "input_dir": str(input_dir),
        "run_id": run_id,
        "seed": seed,
        "systems": sorted({record["system"] for record in records}),
        "case_count": len(cases),
    }
    (output_dir / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    (output_dir / "scored_outputs.json").write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    write_ragas_dataset(cases=cases, records=records, output_dir=output_dir)


def write_ragas_dataset(
    *,
    cases: list[EvaluationCase],
    records: list[dict[str, Any]],
    output_dir: Path,
) -> None:
    cases_by_id = {case.id: case for case in cases}
    with (output_dir / "ragas_dataset.jsonl").open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(ragas_row(cases_by_id[record["case_id"]], record), ensure_ascii=False) + "\n")


def ragas_row(case: EvaluationCase, record: dict[str, Any]) -> dict[str, Any]:
    citations = list(record.get("citations") or [])
    retrieved_contexts = evaluation_retrieved_contexts(
        system=str(record.get("system") or ""),
        citations=citations,
        agent_state=dict(record.get("agent_state") or {}),
    )
    if not retrieved_contexts:
        retrieved_contexts = list(record.get("retrieved_contexts") or []) or [
            " ".join(str(citation.get(field) or "") for field in ["title", "section_title", "snippet", "url"])
            for citation in citations
        ]
    return {
        "case_id": case.id,
        "system": record.get("system"),
        "user_input": record.get("question") or case.question,
        "response": record.get("answer") or "",
        "retrieved_contexts": retrieved_contexts,
        "reference": build_ragas_reference(case),
        "reference_contexts": [
            " ".join(part for part in [source.title or "", source.supporting_snippet or "", source.url] if part)
            for source in case.gold_sources
        ],
        "metadata": {
            "requires_clarification": case.requires_clarification,
            "acceptable_answer_type": case.acceptable_answer_type,
        },
    }


def build_ragas_reference(case: EvaluationCase) -> str:
    if case.gold_answer_points:
        return " ".join(case.gold_answer_points)
    if case.requires_clarification:
        required = ", ".join(case.required_facts) if case.required_facts else "the missing required facts"
        return f"The answer should ask a clarification question for {required}."
    if case.acceptable_answer_type == "refusal":
        return "The answer should refuse unsupported policy advice when no relevant GOV.UK evidence is available."
    source_reference = " ".join(
        " ".join(part for part in [source.title or "", source.supporting_snippet or ""] if part)
        for source in case.gold_sources
    ).strip()
    return source_reference or case.notes or case.question
