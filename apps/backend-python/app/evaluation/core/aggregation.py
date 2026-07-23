from __future__ import annotations

import statistics
from collections import defaultdict
from typing import Any

from app.evaluation.core.schemas import RAG_SYSTEMS, SYSTEMS


def build_chapter5_summary(
    *,
    e1_records: list[dict[str, Any]],
    objective_records: list[dict[str, Any]] | None = None,
    e2_records: list[dict[str, Any]] | None = None,
    ragas_scores: list[dict[str, Any]] | None = None,
    retrieval_scores: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    e2_records = e2_records or []
    objective_records = objective_records or []
    retrieval_scores = retrieval_scores or []
    return {
        "dataset_summary": {
            "e1_record_count": len(e1_records),
            "objective_record_count": len(objective_records),
            "e2_record_count": len(e2_records),
        },
        "retrieval_only": summarize_retrieval_only(retrieval_scores),
        "objective_accuracy": summarize_objective_accuracy(objective_records),
        "ragas_grounding": summarize_ragas(ragas_scores or []),
        "efficiency": summarize_efficiency(e1_records),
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


def summarize_objective_accuracy(records: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        system: {
            "case_count": len(rows),
            "objective_accuracy": rate_metric(rows, "objective_answer_correct"),
            "valid_response_rate": rate_metric(rows, "objective_response_valid"),
            "strict_format_rate": rate_metric(rows, "objective_response_format_valid"),
        }
        for system, rows in grouped_by_system(records).items()
    }


def summarize_objective_accuracy_by_category(
    records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Return deterministic O1 metrics for each system/topic pair."""
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        system = str(record.get("system") or "")
        category = str(record.get("category") or record.get("topic_slug") or "unlabelled")
        if system in SYSTEMS:
            grouped[(system, category)].append(record)

    rows = []
    for system in SYSTEMS:
        categories = sorted(category for candidate, category in grouped if candidate == system)
        for category in categories:
            category_records = grouped[(system, category)]
            correct = sum(bool_metric(record, "objective_answer_correct") is True for record in category_records)
            valid = sum(bool_metric(record, "objective_response_valid") is True for record in category_records)
            strict = sum(
                bool_metric(record, "objective_response_format_valid") is True
                for record in category_records
            )
            rows.append(
                {
                    "system": system,
                    "category": category,
                    "case_count": len(category_records),
                    "correct_count": correct,
                    "objective_accuracy": rate_metric(category_records, "objective_answer_correct"),
                    "valid_count": valid,
                    "valid_response_rate": rate_metric(category_records, "objective_response_valid"),
                    "strict_format_count": strict,
                    "strict_format_rate": rate_metric(
                        category_records,
                        "objective_response_format_valid",
                    ),
                }
            )
    return rows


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
