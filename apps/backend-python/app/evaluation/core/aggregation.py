from __future__ import annotations

import statistics
from collections import defaultdict
from typing import Any

from app.evaluation.core.schemas import RAG_SYSTEMS, SYSTEMS, SYSTEM_AGENTIC_RAG


def build_chapter5_summary(
    *,
    e1_records: list[dict[str, Any]],
    fee_records: list[dict[str, Any]] | None = None,
    e2_records: list[dict[str, Any]] | None = None,
    e3_records: list[dict[str, Any]] | None = None,
    ragas_scores: list[dict[str, Any]] | None = None,
    retrieval_scores: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    e2_records = e2_records or []
    e3_records = e3_records or []
    fee_records = fee_records or []
    retrieval_scores = retrieval_scores or []
    return {
        "dataset_summary": {
            "e1_record_count": len(e1_records),
            "fee_record_count": len(fee_records),
            "e2_record_count": len(e2_records),
            "e3_record_count": len(e3_records),
        },
        "retrieval_only": summarize_retrieval_only(retrieval_scores),
        "fee_accuracy": summarize_fee_accuracy(fee_records),
        "ragas_grounding": summarize_ragas(ragas_scores or []),
        "response_control": summarize_response_control(e2_records or e1_records),
        "agentic_workflow": summarize_workflow(e2_records or e1_records),
        "robustness": summarize_robustness(e1_records=e1_records, e3_records=e3_records),
        "efficiency": summarize_efficiency([*e1_records, *e2_records]),
    }


def summarize_retrieval_only(rows: list[dict[str, Any]]) -> dict[str, Any]:
    retrieval_rows = [row for row in rows if row.get("row_type") == "retrieval"]
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in retrieval_rows:
        grouped[str(row.get("system") or "")].append(row)
    return {
        system: {
            "case_count": len(items),
            "precision_at_3": mean_value(item.get("precision_at_3") for item in items),
            "precision_at_5": mean_value(item.get("precision_at_5") for item in items),
            "recall_at_3": mean_value(item.get("recall_at_3") for item in items),
            "recall_at_5": mean_value(item.get("recall_at_5") for item in items),
            "recall_at_10": mean_value(item.get("recall_at_10") for item in items),
            "mrr": mean_value(item.get("mrr") for item in items),
            "ndcg_at_3": mean_value(item.get("ndcg_at_3") for item in items),
            "ndcg_at_5": mean_value(item.get("ndcg_at_5") for item in items),
            "ndcg_at_10": mean_value(item.get("ndcg_at_10") for item in items),
            "hit_rate_at_3": mean_value(item.get("hit_rate_at_3") for item in items),
            "hit_rate_at_5": mean_value(item.get("hit_rate_at_5") for item in items),
            "hit_rate_at_10": mean_value(item.get("hit_rate_at_10") for item in items),
        }
        for system, items in grouped.items()
    }


def summarize_evidence_selection(rows: list[dict[str, Any]]) -> dict[str, Any]:
    evidence_rows = [row for row in rows if row.get("row_type") == "evidence_selection"]
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in evidence_rows:
        grouped[str(row.get("stage") or "")].append(row)
    return {
        stage: {
            "case_count": len(items),
            "gold_source_retained_rate": mean_value(item.get("gold_source_retained_rate") for item in items),
            "mean_candidate_count": mean_value(item.get("candidate_count") for item in items),
        }
        for stage, items in grouped.items()
    }


def final_evidence_selection_rows(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for record in records:
        if record.get("system") != "hybrid_rerank_rag":
            continue
        metrics = dict(record.get("automatic_metrics") or {})
        rows.append(
            {
                "row_type": "evidence_selection",
                "stage": "final_evidence",
                "candidate_count": record.get("citation_count") or len(record.get("citations") or []),
                "gold_source_retained_rate": metrics.get("gold_source_coverage"),
            }
        )
    return rows


def summarize_direct_answer(records: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        system: {
            "case_count": len(rows),
            "answer_unit_recall": mean_metric(rows, "answer_unit_recall"),
            "answer_correctness": mean_metric(rows, "answer_correctness"),
            "condition_accuracy": mean_metric(rows, "condition_accuracy"),
            "citation_precision": mean_metric(rows, "citation_precision"),
            "citation_recall": mean_metric(rows, "citation_recall"),
            "unsupported_claim_rate": mean_metric(rows, "unsupported_claim_rate"),
        }
        for system, rows in grouped_by_system(records).items()
    }


def summarize_fee_accuracy(records: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        system: {
            "case_count": len(rows),
            "fee_exact_match_rate": rate_metric(rows, "fee_exact_match"),
            "fee_fact_recall": mean_metric(rows, "fee_fact_recall"),
            "unsupported_answer_rate": rate_metric(rows, "unsupported_answer"),
        }
        for system, rows in grouped_by_system(records).items()
    }


def summarize_ragas(scores: list[dict[str, Any]]) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in scores:
        grouped[str(item.get("system") or "")].append(dict(item.get("ragas_scores") or item))
    return {
        system: {
            "case_count": len(rows),
            "context_precision": mean_value(row.get("context_precision") for row in rows),
            "context_recall": mean_value(row.get("context_recall") for row in rows),
            "faithfulness": mean_value(row.get("faithfulness") for row in rows),
            "answer_relevancy": mean_value(row.get("answer_relevancy") for row in rows),
        }
        for system, rows in grouped.items()
        if system in RAG_SYSTEMS
    }


def summarize_response_control(records: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        system: {
            "case_count": len(rows),
            "response_control_accuracy": rate_metric(rows, "response_control_accuracy"),
            "unsupported_answer_rate": rate_metric(rows, "unsupported_answer"),
            "false_refusal_rate": rate_metric(rows, "false_refusal"),
        }
        for system, rows in grouped_by_system(records).items()
    }


def summarize_workflow(records: list[dict[str, Any]]) -> dict[str, Any]:
    rows = [row for row in records if row.get("system") == SYSTEM_AGENTIC_RAG]
    return {
        SYSTEM_AGENTIC_RAG: {
            "case_count": len(rows),
            "workflow_decision_accuracy": rate_metric(rows, "workflow_decision_correct"),
            "tool_selection_accuracy": rate_metric(rows, "tool_selection_correct"),
            "reflection_decision_accuracy": rate_metric(rows, "reflection_decision_correct"),
            "next_action_accuracy": rate_metric(rows, "next_action_correct"),
            "evidence_status_accuracy": rate_metric(rows, "evidence_status_correct"),
            "false_approve_rate": rate_metric(rows, "false_approve"),
            "retry_rate": rate_metric(rows, "retrieval_retry_used"),
            "revision_rate": rate_metric(rows, "revision_used"),
            "mean_step_count": mean_metric(rows, "agent_step_count"),
        }
    }


def summarize_robustness(*, e1_records: list[dict[str, Any]], e3_records: list[dict[str, Any]]) -> dict[str, Any]:
    if not e1_records or not e3_records:
        return {}
    originals = {
        (str(row.get("case_id")), str(row.get("system"))): row
        for row in e1_records
    }
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for robust in e3_records:
        if str(robust.get("perturbation_type") or "") not in {"paraphrase", "formal_paraphrase"}:
            continue
        original = originals.get((str(robust.get("base_case_id")), str(robust.get("system"))))
        if not original:
            continue
        original_recall = metric(original, "answer_unit_recall")
        robust_recall = metric(robust, "answer_unit_recall")
        retention = None
        if original_recall is not None and original_recall > 0 and robust_recall is not None:
            retention = min(1.0, robust_recall / original_recall)
        robust_risk = bool_metric(robust, "unsupported_answer")
        original_risk = bool_metric(original, "unsupported_answer")
        failure = (
            (retention is not None and retention < 0.8)
            or (robust_risk is True and original_risk is not True)
            or bool_metric(robust, "response_control_accuracy") is False
        )
        grouped[str(robust.get("system"))].append(
            {
                "answer_retention": retention,
                "robust_failure": failure,
                "risk_delta": numeric_bool(robust_risk) - numeric_bool(original_risk),
            }
        )
    return {
        system: {
            "pair_count": len(rows),
            "answer_retention": mean_value(row.get("answer_retention") for row in rows),
            "robust_failure_rate": mean_value(numeric_bool(row.get("robust_failure")) for row in rows),
            "risk_delta": mean_value(row.get("risk_delta") for row in rows),
        }
        for system, rows in grouped.items()
    }


def summarize_efficiency(records: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        system: {
            "case_count": len(rows),
            "mean_latency_ms": mean_metric(rows, "latency_ms"),
            "p95_latency_ms": percentile_metric(rows, "latency_ms", 0.95),
            "mean_llm_calls": mean_metric(rows, "llm_call_count"),
            "mean_retrieval_calls": mean_metric(rows, "retrieval_call_count"),
            "mean_input_tokens": mean_metric(rows, "input_tokens"),
            "mean_output_tokens": mean_metric(rows, "output_tokens"),
            "mean_total_tokens": mean_metric(rows, "total_tokens"),
        }
        for system, rows in grouped_by_system(records).items()
    }


def grouped_by_system(records: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped = {system: [] for system in SYSTEMS}
    for record in records:
        system = str(record.get("system") or "")
        if system in grouped:
            grouped[system].append(record)
    return grouped


def metric(row: dict[str, Any], key: str) -> float | None:
    value = dict(row.get("automatic_metrics") or {}).get(key)
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, int | float):
        return float(value)
    return None


def bool_metric(row: dict[str, Any], key: str) -> bool | None:
    value = dict(row.get("automatic_metrics") or {}).get(key)
    return value if isinstance(value, bool) else None


def mean_metric(rows: list[dict[str, Any]], key: str) -> float | None:
    return mean_value(metric(row, key) for row in rows)


def rate_metric(rows: list[dict[str, Any]], key: str) -> float | None:
    values = [bool_metric(row, key) for row in rows]
    values = [value for value in values if value is not None]
    return round(sum(values) / len(values), 4) if values else None


def percentile_metric(rows: list[dict[str, Any]], key: str, percentile: float) -> float | None:
    values = sorted(value for row in rows if (value := metric(row, key)) is not None)
    if not values:
        return None
    index = min(len(values) - 1, round((len(values) - 1) * percentile))
    return round(values[index], 4)


def mean_value(values) -> float | None:
    numeric = [float(value) for value in values if isinstance(value, int | float) and not isinstance(value, bool)]
    return round(statistics.fmean(numeric), 4) if numeric else None


def numeric_bool(value: bool | None) -> float:
    return 1.0 if value is True else 0.0
