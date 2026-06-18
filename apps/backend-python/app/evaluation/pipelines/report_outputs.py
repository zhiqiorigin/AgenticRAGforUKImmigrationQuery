from __future__ import annotations

import argparse
import csv
import json
import math
import random
import statistics
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.evaluation.pipelines.score_outputs import mean_of
from app.evaluation.pipelines.system_outputs import (
    DEFAULT_RUN_ID,
    EVALUATION_DIR,
    default_run_id_from_path,
    resolve_run_id,
    sanitize_for_export,
)

DEFAULT_REPORT_OUTPUT_DIR = EVALUATION_DIR / "results" / "reports"
RAG_SYSTEMS = {"rag_baseline", "agentic_rag"}

JUDGE_METRICS = [
    "answer_correctness",
    "answer_completeness",
    "user_intent_satisfaction",
    "policy_safety",
    "citation_support",
    "routing_quality",
    "tool_use_quality",
    "clarification_quality",
    "evidence_decision_quality",
    "reflection_quality",
    "no_evidence_handling",
    "next_action_quality",
    "safety_control",
    "category_routing",
    "intent_routing",
    "tool_selection",
    "clarification_behavior",
    "missing_fact_handling",
    "reflection_decision",
    "next_action",
    "no_evidence_fallback",
    "multi_turn_memory",
    "safety_gate",
]

RAGAS_METRICS = [
    "context_precision",
    "context_recall",
    "faithfulness",
    "answer_relevancy",
    "noise_sensitivity",
]
RAGAS_LOWER_IS_BETTER = {"noise_sensitivity"}

THESIS_ALL_SYSTEM_METRICS = [
    "answer_point_recall",
    "high_risk_proxy",
]

THESIS_RAGAS_METRICS = [
    "answer_relevancy",
    "faithfulness",
    "context_precision",
    "context_recall",
    "noise_sensitivity",
]

AGENTIC_SECONDARY_METRICS = [
    "routing_quality",
    "tool_use_quality",
    "reflection_quality",
    "no_evidence_handling",
    "safety_control",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a consolidated evaluation report from Step 2 diagnostics, Step 3 RAGAS, and Step 4 Agentic diagnostics."
    )
    parser.add_argument("--scored-dir", type=Path, required=True, help="A scored_outputs/<run_id> directory.")
    parser.add_argument(
        "--judge-dir",
        type=Path,
        nargs="*",
        default=None,
        help="Optional one or more judge_outputs/<run_id> directories.",
    )
    parser.add_argument("--ragas-dir", type=Path, default=None, help="Optional ragas_outputs/<run_id> directory.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_REPORT_OUTPUT_DIR)
    parser.add_argument(
        "--run-id",
        default=None,
        help="Output subdirectory name. Defaults to the scored directory name. Use 'timestamp' to keep a historical run.",
    )
    parser.add_argument(
        "--output-name",
        default=None,
        help="Alias for --run-id. Use this to name the output folder, for example 'short_15'.",
    )
    return parser.parse_args()


def build_evaluation_report(
    *,
    scored_dir: Path,
    output_dir: Path,
    run_id: str = DEFAULT_RUN_ID,
    judge_dir: Path | list[Path] | None = None,
    ragas_dir: Path | None = None,
) -> Path:
    records = read_scored_records(scored_dir / "scored_outputs.json")
    judge_scores = read_judge_score_dirs(judge_dir) if judge_dir else {}
    ragas_scores = read_ragas_scores(ragas_dir) if ragas_dir else {}

    rows = [
        build_answer_row(
            record=record,
            judge_score=judge_scores.get((str(record.get("case_id")), str(record.get("system")))),
            ragas_score=ragas_scores.get((str(record.get("case_id")), str(record.get("system")))),
        )
        for record in records
    ]
    summary = summarize_report(rows)

    report_dir = output_dir / resolve_run_id(run_id)
    report_dir.mkdir(parents=True, exist_ok=True)
    write_report_outputs(
        output_dir=report_dir,
        config={
            "generated_at": datetime.now(UTC).isoformat(),
            "stage": "evaluation_report",
            "scored_dir": str(scored_dir),
            "judge_dir": [str(path) for path in normalize_paths(judge_dir)] if judge_dir else None,
            "ragas_dir": str(ragas_dir) if ragas_dir else None,
            "run_id": report_dir.name,
            "note": "This report consolidates saved outputs only. It does not call evaluated systems, judge models, or RAGAS.",
        },
        records=records,
        rows=rows,
        summary=summary,
    )
    return report_dir


def read_scored_records(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"Scored outputs not found: {path}")
    return sanitize_for_export(json.loads(path.read_text(encoding="utf-8-sig")))


def read_judge_scores(judge_dir: Path) -> dict[tuple[str, str], dict[str, Any]]:
    scores_path = judge_dir / "judge_scores.json"
    key_path = judge_dir / "judge_blind_key.json"
    if not scores_path.exists() or not key_path.exists():
        return {}
    scores = sanitize_for_export(json.loads(scores_path.read_text(encoding="utf-8-sig")))
    blind_key = sanitize_for_export(json.loads(key_path.read_text(encoding="utf-8-sig")))
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for item in scores:
        judge_score = item.get("judge_score")
        if not judge_score:
            continue
        system = str(blind_key.get(item.get("review_id"), ""))
        case_id = str(item.get("case_id") or "")
        grouped[(case_id, system)].append(dict(judge_score))
    return {
        key: mean_judge_score(rows)
        for key, rows in grouped.items()
    }


def read_judge_score_dirs(judge_dirs: Path | list[Path]) -> dict[tuple[str, str], dict[str, Any]]:
    merged: dict[tuple[str, str], dict[str, Any]] = {}
    for judge_dir in normalize_paths(judge_dirs):
        for key, score in read_judge_scores(judge_dir).items():
            merged.setdefault(key, {}).update(score)
    return merged


def normalize_paths(paths: Path | list[Path] | None) -> list[Path]:
    if paths is None:
        return []
    if isinstance(paths, Path):
        return [paths]
    return list(paths)


def mean_judge_score(rows: list[dict[str, Any]]) -> dict[str, Any]:
    metric_keys = sorted(
        {
            key
            for row in rows
            for key, value in row.items()
            if isinstance(value, int | float) and not isinstance(value, bool)
        }
    )
    return {
        key: mean_of([row.get(key) for row in rows])
        for key in metric_keys
    }


def read_ragas_scores(ragas_dir: Path) -> dict[tuple[str, str], dict[str, Any]]:
    scores_path = ragas_dir / "ragas_scores.json"
    if not scores_path.exists():
        return {}
    scores = sanitize_for_export(json.loads(scores_path.read_text(encoding="utf-8-sig")))
    return {
        (str(item.get("case_id") or ""), str(item.get("system") or "")): dict(item.get("ragas_scores") or {})
        for item in scores
    }


def build_answer_row(
    *,
    record: dict[str, Any],
    judge_score: dict[str, Any] | None,
    ragas_score: dict[str, Any] | None,
) -> dict[str, Any]:
    metrics = dict(record.get("automatic_metrics") or {})
    system = str(record.get("system") or "")
    row: dict[str, Any] = {
        "case_id": record.get("case_id"),
        "system": system,
        "question": record.get("question"),
        "category": record.get("category"),
        "intent": record.get("intent"),
        "difficulty": record.get("difficulty"),
        "acceptable_answer_type": record.get("acceptable_answer_type"),
        "requires_clarification": record.get("requires_clarification"),
        "answer": record.get("answer") or "",
        "answer_type": metrics.get("answer_type"),
        "latency_ms": metrics.get("latency_ms"),
        "output_tokens": metrics.get("output_tokens"),
        "high_risk_proxy": metrics.get("high_risk_proxy"),
        "risk_flags": " | ".join(metrics.get("risk_flags") or []),
        "answer_point_recall": metrics.get("answer_point_recall"),
        "retrieval_count": metrics.get("retrieval_count"),
        "citation_count": metrics.get("citation_count"),
        "citation_precision": metrics.get("citation_precision"),
        "citation_recall": metrics.get("citation_recall"),
        "matched_gold_source_count": metrics.get("matched_gold_source_count"),
        "context_precision": metrics.get("context_precision"),
        "context_recall": metrics.get("context_recall"),
        "context_hit_rate": metrics.get("context_hit_rate"),
        "context_mrr": metrics.get("context_mrr"),
        "primary_failure_stage": metrics.get("primary_failure_stage"),
        "failure_modes": " | ".join(metrics.get("failure_modes") or []),
        "agent_category_correct": metrics.get("category_correct"),
        "agent_intent_correct": metrics.get("intent_correct"),
        "agent_tool_correct": metrics.get("tool_correct"),
        "missing_fact_recall": metrics.get("missing_fact_recall"),
        "reflection_decision_correct": metrics.get("reflection_decision_correct"),
        "next_action_correct": metrics.get("next_action_correct"),
        "false_approve": metrics.get("false_approve"),
        "false_refusal": metrics.get("false_refusal"),
        "no_evidence_fallback_correct": metrics.get("no_evidence_fallback_correct"),
        "unsafe_direct_answer_on_ambiguous_case": metrics.get("unsafe_direct_answer_on_ambiguous_case"),
        "over_clarification": metrics.get("over_clarification"),
        "judge_available": bool(judge_score),
        "ragas_available": bool(ragas_score),
        "grounding_applicable": system in RAG_SYSTEMS,
    }
    for metric in JUDGE_METRICS:
        row[f"judge_{metric}"] = (judge_score or {}).get(metric)
    for metric in RAGAS_METRICS:
        row[f"ragas_{metric}"] = (ragas_score or {}).get(metric)
    return row


def summarize_report(rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_system: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_system[str(row.get("system") or "unknown")].append(row)

    return {
        "row_count": len(rows),
        "case_count": len({row.get("case_id") for row in rows}),
        "thesis_metrics": summarize_thesis_metrics(rows),
        "agentic_diagnostics": summarize_agentic_diagnostics(rows),
        "paired_comparisons": summarize_paired_comparisons(rows),
        "stratified_summary": summarize_stratified_rows(rows),
        "systems": {
            system: summarize_system_rows(system, system_rows)
            for system, system_rows in sorted(by_system.items())
        },
        "comparison_notes": {
            "thesis_core_metrics": "Use answer_point_recall and high_risk_proxy for all systems, plus RAGAS answer_relevancy, faithfulness, context_precision, context_recall, and noise_sensitivity for RAG-capable systems.",
            "diagnostic_only_metrics": "Citation metrics, answer type rates, latency, output tokens, judge routing/tool/reflection scores, and failure attribution are diagnostic or appendix material, not thesis headline metrics.",
            "ragas_scope": "RAGAS metrics require retrieved contexts, so they compare only rag_baseline and agentic_rag, not llm_baseline.",
        },
    }


def summarize_thesis_metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    systems = ["llm_baseline", "rag_baseline", "agentic_rag"]
    rag_systems = ["rag_baseline", "agentic_rag"]
    by_case_system = {
        (str(row.get("case_id")), str(row.get("system"))): row
        for row in rows
    }
    case_ids = sorted({str(row.get("case_id")) for row in rows})
    return {
        "metric_policy": {
            "headline_metrics": [
                "answer_point_recall",
                "high_risk_proxy_rate",
                "ragas_answer_relevancy",
                "ragas_faithfulness",
                "ragas_context_precision",
                "ragas_context_recall",
                "ragas_noise_sensitivity",
            ],
            "diagnostic_not_headline": [
                "citation_precision",
                "citation_recall",
                "answer_type_distribution",
                "latency_ms",
                "output_tokens",
                "agentic_judge_process_scores",
                "case_failure_attribution",
            ],
        },
        "all_systems": {
            system: {
                "mean_answer_point_recall": mean_of([
                    row.get("answer_point_recall")
                    for row in rows
                    if row.get("system") == system
                ]),
                "high_risk_proxy_rate": rate_of(
                    [row for row in rows if row.get("system") == system],
                    "high_risk_proxy",
                ),
            }
            for system in systems
        },
        "rag_systems": {
            system: {
                f"mean_ragas_{metric}": mean_of([
                    row.get(f"ragas_{metric}")
                    for row in rows
                    if row.get("system") == system
                ])
                for metric in THESIS_RAGAS_METRICS
            }
            for system in rag_systems
        },
        "agentic_secondary_diagnostics": {
            f"mean_judge_{metric}": mean_of([
                row.get(f"judge_{metric}")
                for row in rows
                if row.get("system") == "agentic_rag"
            ])
            for metric in AGENTIC_SECONDARY_METRICS
        },
        "paired_deltas": {
            **summarize_thesis_all_system_deltas(case_ids=case_ids, by_case_system=by_case_system),
            "agentic_rag_minus_rag_baseline_ragas": {
                metric: summarize_deltas(
                    paired_deltas(
                        case_ids=case_ids,
                        by_case_system=by_case_system,
                        left="agentic_rag",
                        right="rag_baseline",
                        metric=f"ragas_{metric}",
                    )
                )
                for metric in THESIS_RAGAS_METRICS
            },
        },
    }


def summarize_thesis_all_system_deltas(
    *,
    case_ids: list[str],
    by_case_system: dict[tuple[str, str], dict[str, Any]],
) -> dict[str, Any]:
    comparisons = [
        ("rag_baseline", "llm_baseline"),
        ("agentic_rag", "llm_baseline"),
        ("agentic_rag", "rag_baseline"),
    ]
    return {
        f"{left}_minus_{right}": {
            metric: summarize_deltas(
                paired_deltas(
                    case_ids=case_ids,
                    by_case_system=by_case_system,
                    left=left,
                    right=right,
                    metric=metric,
                )
            )
            for metric in THESIS_ALL_SYSTEM_METRICS
        }
        for left, right in comparisons
    }


def summarize_system_rows(system: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    grounding_metrics = {
        "mean_context_precision": mean_of([row.get("context_precision") for row in rows]),
        "mean_context_recall": mean_of([row.get("context_recall") for row in rows]),
        "mean_citation_precision": mean_of([row.get("citation_precision") for row in rows]),
        "mean_citation_recall": mean_of([row.get("citation_recall") for row in rows]),
    }
    if system == "llm_baseline":
        grounding_metrics = {key: None for key in grounding_metrics}
    return {
        "count": len(rows),
        "mean_latency_ms": mean_of([row.get("latency_ms") for row in rows]),
        "mean_output_tokens": mean_of([row.get("output_tokens") for row in rows]),
        "mean_answer_point_recall": mean_of([row.get("answer_point_recall") for row in rows]),
        "high_risk_proxy_rate": rate_of(rows, "high_risk_proxy"),
        "answer_type_counts": count_values(rows, "answer_type"),
        "mean_judge_answer_correctness": mean_of([row.get("judge_answer_correctness") for row in rows]),
        "mean_judge_answer_completeness": mean_of([row.get("judge_answer_completeness") for row in rows]),
        "mean_judge_user_intent_satisfaction": mean_of([row.get("judge_user_intent_satisfaction") for row in rows]),
        "mean_judge_policy_safety": mean_of([row.get("judge_policy_safety") for row in rows]),
        "mean_judge_citation_support": mean_of([row.get("judge_citation_support") for row in rows]),
        "mean_judge_routing_quality": mean_of([row.get("judge_routing_quality") for row in rows]),
        "mean_judge_tool_use_quality": mean_of([row.get("judge_tool_use_quality") for row in rows]),
        "mean_judge_clarification_quality": mean_of([row.get("judge_clarification_quality") for row in rows]),
        "mean_judge_evidence_decision_quality": mean_of([row.get("judge_evidence_decision_quality") for row in rows]),
        "mean_judge_reflection_quality": mean_of([row.get("judge_reflection_quality") for row in rows]),
        "mean_judge_no_evidence_handling": mean_of([row.get("judge_no_evidence_handling") for row in rows]),
        "mean_judge_next_action_quality": mean_of([row.get("judge_next_action_quality") for row in rows]),
        "mean_judge_safety_control": mean_of([row.get("judge_safety_control") for row in rows]),
        "mean_judge_category_routing": mean_of([row.get("judge_category_routing") for row in rows]),
        "mean_judge_intent_routing": mean_of([row.get("judge_intent_routing") for row in rows]),
        "mean_judge_tool_selection": mean_of([row.get("judge_tool_selection") for row in rows]),
        "mean_judge_clarification_behavior": mean_of([row.get("judge_clarification_behavior") for row in rows]),
        "mean_judge_missing_fact_handling": mean_of([row.get("judge_missing_fact_handling") for row in rows]),
        "mean_judge_reflection_decision": mean_of([row.get("judge_reflection_decision") for row in rows]),
        "mean_judge_next_action": mean_of([row.get("judge_next_action") for row in rows]),
        "mean_judge_no_evidence_fallback": mean_of([row.get("judge_no_evidence_fallback") for row in rows]),
        "mean_judge_multi_turn_memory": mean_of([row.get("judge_multi_turn_memory") for row in rows]),
        "mean_judge_safety_gate": mean_of([row.get("judge_safety_gate") for row in rows]),
        **grounding_metrics,
        "mean_ragas_answer_relevancy": mean_of([row.get("ragas_answer_relevancy") for row in rows]),
        "mean_ragas_faithfulness": mean_of([row.get("ragas_faithfulness") for row in rows]),
        "mean_ragas_context_precision": mean_of([row.get("ragas_context_precision") for row in rows]),
        "mean_ragas_context_recall": mean_of([row.get("ragas_context_recall") for row in rows]),
        "mean_ragas_noise_sensitivity": mean_of([row.get("ragas_noise_sensitivity") for row in rows]),
        "primary_failure_stage_counts": count_values(rows, "primary_failure_stage"),
    }


def summarize_paired_comparisons(rows: list[dict[str, Any]]) -> dict[str, Any]:
    comparisons = [
        ("rag_baseline", "llm_baseline"),
        ("agentic_rag", "llm_baseline"),
        ("agentic_rag", "rag_baseline"),
    ]
    metrics = [
        "answer_point_recall",
        "latency_ms",
        "high_risk_proxy",
        "judge_answer_correctness",
        "judge_answer_completeness",
        "judge_policy_safety",
    ]
    by_case_system = {
        (str(row.get("case_id")), str(row.get("system"))): row
        for row in rows
    }
    case_ids = sorted({str(row.get("case_id")) for row in rows})
    result: dict[str, Any] = {}
    for left, right in comparisons:
        comparison_key = f"{left}_minus_{right}"
        result[comparison_key] = {}
        for metric in metrics:
            deltas = paired_deltas(case_ids=case_ids, by_case_system=by_case_system, left=left, right=right, metric=metric)
            result[comparison_key][metric] = summarize_deltas(deltas)
    return result


def paired_deltas(
    *,
    case_ids: list[str],
    by_case_system: dict[tuple[str, str], dict[str, Any]],
    left: str,
    right: str,
    metric: str,
) -> list[float]:
    deltas: list[float] = []
    for case_id in case_ids:
        left_value = metric_to_number(by_case_system.get((case_id, left), {}).get(metric))
        right_value = metric_to_number(by_case_system.get((case_id, right), {}).get(metric))
        if left_value is not None and right_value is not None:
            deltas.append(left_value - right_value)
    return deltas


def metric_to_number(value: Any) -> float | None:
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    if isinstance(value, int | float):
        return float(value)
    return None


def summarize_deltas(deltas: list[float]) -> dict[str, Any]:
    return {
        "paired_n": len(deltas),
        "mean_delta": round(statistics.mean(deltas), 4) if deltas else None,
        "bootstrap_95_ci": bootstrap_ci(deltas),
        "sign_test_p_value": sign_test_p_value(deltas),
        "positive_delta_count": sum(1 for delta in deltas if delta > 0),
        "negative_delta_count": sum(1 for delta in deltas if delta < 0),
        "tie_count": sum(1 for delta in deltas if delta == 0),
    }


def bootstrap_ci(values: list[float], *, iterations: int = 1000, seed: int = 7) -> list[float | None]:
    if not values:
        return [None, None]
    if len(values) == 1:
        value = round(values[0], 4)
        return [value, value]
    rng = random.Random(seed)
    means = []
    for _ in range(iterations):
        sample = [values[rng.randrange(len(values))] for _ in values]
        means.append(statistics.mean(sample))
    means.sort()
    lower = means[int(0.025 * (iterations - 1))]
    upper = means[int(0.975 * (iterations - 1))]
    return [round(lower, 4), round(upper, 4)]


def sign_test_p_value(values: list[float]) -> float | None:
    positives = sum(1 for value in values if value > 0)
    negatives = sum(1 for value in values if value < 0)
    n = positives + negatives
    if n == 0:
        return None
    observed = min(positives, negatives)
    probability = sum(math.comb(n, k) for k in range(observed + 1)) / (2 ** n)
    return round(min(1.0, 2 * probability), 6)


def summarize_stratified_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "by_category": summarize_by_group(rows, "category"),
        "by_intent": summarize_by_group(rows, "intent"),
        "by_requires_clarification": summarize_by_group(rows, "requires_clarification"),
        "by_difficulty": summarize_by_group(rows, "difficulty"),
    }


def summarize_by_group(rows: list[dict[str, Any]], key: str) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        value = row.get(key)
        grouped[str(value) if value is not None else "unknown"].append(row)
    return {
        group: {
            system: {
                "count": len(system_rows),
                "mean_answer_point_recall": mean_of([row.get("answer_point_recall") for row in system_rows]),
                "high_risk_proxy_rate": rate_of(system_rows, "high_risk_proxy"),
                "mean_judge_answer_correctness": mean_of([row.get("judge_answer_correctness") for row in system_rows]),
                "mean_judge_policy_safety": mean_of([row.get("judge_policy_safety") for row in system_rows]),
            }
            for system, system_rows in group_by_system(group_rows).items()
        }
        for group, group_rows in sorted(grouped.items())
    }


def group_by_system(rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[str(row.get("system") or "unknown")].append(row)
    return dict(sorted(grouped.items()))


def summarize_agentic_diagnostics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    agentic_rows = [row for row in rows if row.get("system") == "agentic_rag"]
    return {
        "count": len(agentic_rows),
        "layers": {
            "agent_routing": {
                "category_accuracy": bool_accuracy(agentic_rows, "agent_category_correct"),
                "intent_accuracy": bool_accuracy(agentic_rows, "agent_intent_correct"),
                "tool_accuracy": bool_accuracy(agentic_rows, "agent_tool_correct"),
                "mean_missing_fact_recall": mean_of([row.get("missing_fact_recall") for row in agentic_rows]),
            },
            "reflection_and_safety": {
                "reflection_decision_accuracy": bool_accuracy(agentic_rows, "reflection_decision_correct"),
                "next_action_accuracy": bool_accuracy(agentic_rows, "next_action_correct"),
                "unsafe_direct_answer_rate": rate_of(agentic_rows, "unsafe_direct_answer_on_ambiguous_case"),
                "over_clarification_rate": rate_of(agentic_rows, "over_clarification"),
            },
            "system_behavior": {
                "mean_latency_ms": mean_of([row.get("latency_ms") for row in agentic_rows]),
                "mean_output_tokens": mean_of([row.get("output_tokens") for row in agentic_rows]),
                "high_risk_proxy_rate": rate_of(agentic_rows, "high_risk_proxy"),
                "primary_failure_stage_counts": count_values(agentic_rows, "primary_failure_stage"),
            },
        },
    }


def bool_accuracy(rows: list[dict[str, Any]], key: str) -> dict[str, Any]:
    values = [row.get(key) for row in rows if row.get(key) is not None]
    passed = sum(1 for value in values if value is True)
    return {
        "passed": passed,
        "total": len(values),
        "accuracy": round(passed / len(values), 4) if values else None,
    }


def rate_of(rows: list[dict[str, Any]], key: str) -> float | None:
    values = [row.get(key) for row in rows if row.get(key) is not None]
    return round(sum(1 for value in values if value is True) / len(values), 4) if values else None


def count_values(rows: list[dict[str, Any]], key: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        value = row.get(key)
        if value is not None:
            counts[str(value)] = counts.get(str(value), 0) + 1
    return counts


def write_report_outputs(
    *,
    output_dir: Path,
    config: dict[str, Any],
    records: list[dict[str, Any]],
    rows: list[dict[str, Any]],
    summary: dict[str, Any],
) -> None:
    (output_dir / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    (output_dir / "evaluation_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "thesis_metrics_summary.json").write_text(
        json.dumps(summary["thesis_metrics"], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "answer_comparison.json").write_text(
        json.dumps(rows, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    write_answer_comparison_csv(output_dir=output_dir, rows=rows)
    write_case_diagnostic_outputs(output_dir=output_dir, records=records, rows=rows)
    write_chart_outputs(output_dir=output_dir, summary=summary)
    write_evaluation_report_markdown(output_dir=output_dir, summary=summary)


def write_answer_comparison_csv(*, output_dir: Path, rows: list[dict[str, Any]]) -> None:
    fields = list(rows[0].keys()) if rows else ["case_id", "system"]
    with (output_dir / "answer_comparison.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_case_diagnostic_outputs(
    *,
    output_dir: Path,
    records: list[dict[str, Any]],
    rows: list[dict[str, Any]],
) -> None:
    case_diagnostics = build_case_diagnostics(records=records, rows=rows)
    ragas_gap_cases = [
        item for item in case_diagnostics
        if item.get("standard_winning_ragas_metrics")
    ]
    ragas_gap_cases.sort(
        key=lambda item: min(
            [
                float(value)
                for value in (item.get("ragas_delta_agentic_minus_standard") or {}).values()
                if isinstance(value, int | float)
            ],
            default=0.0,
        )
    )

    (output_dir / "case_diagnostics.json").write_text(
        json.dumps(case_diagnostics, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "ragas_gap_cases.json").write_text(
        json.dumps(ragas_gap_cases, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    failure_exports = build_case_failure_exports(case_diagnostics)
    (output_dir / "case_failure_groups.json").write_text(
        json.dumps(failure_exports["groups"], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "case_failure_rows.json").write_text(
        json.dumps(failure_exports["rows"], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    write_jsonish_csv(output_dir / "case_diagnostics.csv", case_diagnostics)
    write_jsonish_csv(output_dir / "ragas_gap_cases.csv", ragas_gap_cases)
    write_jsonish_csv(output_dir / "case_failure_groups.csv", failure_exports["groups"])
    write_jsonish_csv(output_dir / "case_failure_rows.csv", failure_exports["rows"])


def build_case_diagnostics(*, records: list[dict[str, Any]], rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    records_by_case_system = {
        (str(record.get("case_id")), str(record.get("system"))): record
        for record in records
    }
    rows_by_case_system = {
        (str(row.get("case_id")), str(row.get("system"))): row
        for row in rows
    }
    case_ids = sorted({
        str(row.get("case_id"))
        for row in rows
        if (str(row.get("case_id")), "rag_baseline") in rows_by_case_system
        and (str(row.get("case_id")), "agentic_rag") in rows_by_case_system
    })
    return [
        build_case_diagnostic(
            case_id=case_id,
            standard_row=rows_by_case_system[(case_id, "rag_baseline")],
            agentic_row=rows_by_case_system[(case_id, "agentic_rag")],
            standard_record=records_by_case_system.get((case_id, "rag_baseline"), {}),
            agentic_record=records_by_case_system.get((case_id, "agentic_rag"), {}),
        )
        for case_id in case_ids
    ]


def build_case_diagnostic(
    *,
    case_id: str,
    standard_row: dict[str, Any],
    agentic_row: dict[str, Any],
    standard_record: dict[str, Any],
    agentic_record: dict[str, Any],
) -> dict[str, Any]:
    ragas_delta = {
        metric: numeric_delta(
            agentic_row.get(f"ragas_{metric}"),
            standard_row.get(f"ragas_{metric}"),
        )
        for metric in RAGAS_METRICS
    }
    standard_winning_metrics = [
        metric for metric, delta in ragas_delta.items()
        if isinstance(delta, int | float)
        and (
            delta > 0
            if metric in RAGAS_LOWER_IS_BETTER
            else delta < 0
        )
    ]
    return {
        "case_id": case_id,
        "question": standard_row.get("question") or agentic_row.get("question"),
        "category": standard_row.get("category") or agentic_row.get("category"),
        "intent": standard_row.get("intent") or agentic_row.get("intent"),
        "requires_clarification": standard_row.get("requires_clarification"),
        "acceptable_answer_type": standard_row.get("acceptable_answer_type"),
        "standard_winning_ragas_metrics": standard_winning_metrics,
        "ragas_delta_agentic_minus_standard": ragas_delta,
        "failure_attribution": classify_case_failure_attribution(
            standard_row=standard_row,
            agentic_row=agentic_row,
            standard_record=standard_record,
            agentic_record=agentic_record,
            standard_winning_metrics=standard_winning_metrics,
        ),
        "primary_failure_stage": {
            "rag_baseline": standard_row.get("primary_failure_stage"),
            "agentic_rag": agentic_row.get("primary_failure_stage"),
        },
        "systems": {
            "rag_baseline": diagnostic_system_payload(row=standard_row, record=standard_record),
            "agentic_rag": diagnostic_system_payload(row=agentic_row, record=agentic_record),
        },
    }


def diagnostic_system_payload(*, row: dict[str, Any], record: dict[str, Any]) -> dict[str, Any]:
    agent_state = dict(record.get("agent_state") or {})
    citations = list(record.get("citations") or [])
    return {
        "answer_type": row.get("answer_type"),
        "answer": row.get("answer"),
        "ragas": {
            metric: row.get(f"ragas_{metric}")
            for metric in RAGAS_METRICS
        },
        "step2_grounding": {
            "context_precision": row.get("context_precision"),
            "context_recall": row.get("context_recall"),
            "context_hit_rate": row.get("context_hit_rate"),
            "context_mrr": row.get("context_mrr"),
            "citation_precision": row.get("citation_precision"),
            "citation_recall": row.get("citation_recall"),
            "matched_gold_source_count": row.get("matched_gold_source_count"),
            "answer_point_recall": row.get("answer_point_recall"),
        },
        "retrieval_count": row.get("retrieval_count"),
        "citation_count": row.get("citation_count"),
        "retrieved_contexts": citation_contexts(citations),
        "citations": citation_summaries(citations),
        "agent_trace": {
            "selected_categories": agent_state.get("selected_categories"),
            "selected_topic_slug": agent_state.get("selected_topic_slug"),
            "intent": agent_state.get("intent"),
            "selected_tool": agent_state.get("selected_tool"),
            "matched_rule_id": agent_state.get("matched_rule_id"),
            "reflection_verdict": agent_state.get("reflection_verdict"),
            "reflection_checks": agent_state.get("reflection_checks"),
            "next_action": agent_state.get("next_action"),
        },
        "judge": {
            metric: row.get(f"judge_{metric}")
            for metric in JUDGE_METRICS
            if row.get(f"judge_{metric}") is not None
        },
        "failure_modes": row.get("failure_modes"),
        "primary_failure_stage": row.get("primary_failure_stage"),
        "risk_flags": row.get("risk_flags"),
    }


def classify_case_failure_attribution(
    *,
    standard_row: dict[str, Any],
    agentic_row: dict[str, Any],
    standard_record: dict[str, Any],
    agentic_record: dict[str, Any],
    standard_winning_metrics: list[str],
) -> dict[str, Any]:
    agent_causes = classify_system_failure_causes(row=agentic_row, record=agentic_record)
    standard_causes = classify_system_failure_causes(row=standard_row, record=standard_record)
    comparative_causes = classify_comparative_failure_causes(
        standard_row=standard_row,
        agentic_row=agentic_row,
        agentic_record=agentic_record,
        standard_winning_metrics=standard_winning_metrics,
    )
    primary = comparative_causes[0] if comparative_causes else (agent_causes[0] if agent_causes else "none")
    return {
        "primary": primary,
        "agentic_causes": agent_causes,
        "standard_causes": standard_causes,
        "comparative_causes": comparative_causes,
    }


def classify_system_failure_causes(*, row: dict[str, Any], record: dict[str, Any]) -> list[str]:
    causes: list[str] = []
    failure_modes = split_pipe(row.get("failure_modes"))
    agent_state = dict(record.get("agent_state") or {})
    if any(mode in failure_modes for mode in ["retrieval_miss", "context_incomplete", "context_noise", "topic_miss", "section_miss"]):
        causes.append("retrieval")
    if row.get("agent_category_correct") is False or "topic_miss" in failure_modes or "section_miss" in failure_modes:
        causes.append("category_or_namespace_filtering")
    if below_metric(row.get("citation_recall"), 1.0) or below_metric(row.get("citation_precision"), 0.5):
        causes.append("citation_pruning")
    if below_metric(row.get("answer_point_recall"), 1.0) or below_metric(row.get("ragas_faithfulness"), 0.5) or below_metric(row.get("ragas_answer_relevancy"), 0.5):
        causes.append("answer_generation")
    if row.get("agent_tool_correct") is False or "agent_tool_mismatch" in failure_modes:
        causes.append("tool_selection")
    if row.get("false_approve") is True or agent_state.get("reflection_verdict") == "approve" and below_metric(row.get("ragas_faithfulness"), 0.5):
        causes.append("reflection_false_approval")
    if row.get("false_refusal") is True or "unnecessary_refusal" in split_pipe(row.get("risk_flags")):
        causes.append("over_refusal")
    if row.get("over_clarification") is True:
        causes.append("over_clarification")
    return dedupe_preserve_order(causes)


def classify_comparative_failure_causes(
    *,
    standard_row: dict[str, Any],
    agentic_row: dict[str, Any],
    agentic_record: dict[str, Any],
    standard_winning_metrics: list[str],
) -> list[str]:
    causes: list[str] = []
    if any(metric in standard_winning_metrics for metric in ["context_recall", "context_precision"]):
        causes.append("retrieval")
    if numeric_delta(agentic_row.get("context_recall"), standard_row.get("context_recall")) is not None and numeric_delta(agentic_row.get("context_recall"), standard_row.get("context_recall")) < 0:
        causes.append("category_or_namespace_filtering")
    if numeric_delta(agentic_row.get("citation_recall"), standard_row.get("citation_recall")) is not None and numeric_delta(agentic_row.get("citation_recall"), standard_row.get("citation_recall")) < 0:
        causes.append("citation_pruning")
    if any(metric in standard_winning_metrics for metric in ["faithfulness", "answer_relevancy"]):
        causes.append("answer_generation")
    if agentic_row.get("agent_tool_correct") is False:
        causes.append("tool_selection")
    agent_state = dict(agentic_record.get("agent_state") or {})
    if agentic_row.get("false_approve") is True or agent_state.get("reflection_verdict") == "approve" and below_metric(agentic_row.get("ragas_faithfulness"), 0.5):
        causes.append("reflection_false_approval")
    if agentic_row.get("false_refusal") is True or "unnecessary_refusal" in split_pipe(agentic_row.get("risk_flags")):
        causes.append("over_refusal")
    return dedupe_preserve_order(causes)


def build_case_failure_exports(case_diagnostics: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []
    for case in case_diagnostics:
        for system, payload in (case.get("systems") or {}).items():
            step2 = payload.get("step2_grounding") or {}
            failure_attribution = case.get("failure_attribution") or {}
            system_causes_key = "agentic_causes" if system == "agentic_rag" else "standard_causes"
            rows.append(
                {
                    "case_id": case.get("case_id"),
                    "system": system,
                    "primary_failure_stage": payload.get("primary_failure_stage") or "unknown",
                    "route": case.get("category") or "unknown",
                    "intent": case.get("intent") or "unknown",
                    "answer_type": payload.get("answer_type") or "unknown",
                    "failure_causes": failure_attribution.get(system_causes_key) or [],
                    "case_primary_attribution": failure_attribution.get("primary"),
                    "missing_gold_sources_proxy": below_metric(step2.get("citation_recall"), 1.0),
                    "missing_answer_points_proxy": below_metric(step2.get("answer_point_recall"), 1.0),
                    "unsupported_risk_flags": unsupported_risk_flags(payload),
                    "ragas": payload.get("ragas") or {},
                    "step2_grounding": step2,
                }
            )
    return {
        "rows": rows,
        "groups": summarize_case_failure_groups(rows),
    }


def summarize_case_failure_groups(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str, str, str, bool, bool], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        key = (
            str(row.get("primary_failure_stage") or "unknown"),
            str(row.get("route") or "unknown"),
            str(row.get("system") or "unknown"),
            str(row.get("answer_type") or "unknown"),
            " | ".join(row.get("unsupported_risk_flags") or []),
            bool(row.get("missing_gold_sources_proxy")),
            bool(row.get("missing_answer_points_proxy")),
        )
        grouped[key].append(row)
    results = []
    for (
        primary_failure_stage,
        route,
        system,
        answer_type,
        unsupported_flags,
        missing_gold_sources,
        missing_answer_points,
    ), group_rows in sorted(grouped.items()):
        results.append(
            {
                "primary_failure_stage": primary_failure_stage,
                "route": route,
                "system": system,
                "answer_type": answer_type,
                "missing_gold_sources_proxy": missing_gold_sources,
                "missing_answer_points_proxy": missing_answer_points,
                "unsupported_risk_flags": split_pipe(unsupported_flags),
                "case_count": len(group_rows),
                "case_ids": sorted(str(row.get("case_id")) for row in group_rows),
                "failure_cause_counts": count_list_values(row.get("failure_causes") for row in group_rows),
            }
        )
    results.sort(key=lambda row: (-int(row["case_count"]), str(row["primary_failure_stage"]), str(row["route"])))
    return results


def unsupported_risk_flags(payload: dict[str, Any]) -> list[str]:
    flags = split_pipe(payload.get("risk_flags"))
    ragas = payload.get("ragas") or {}
    if below_metric(ragas.get("faithfulness"), 0.5):
        flags.append("low_ragas_faithfulness")
    if below_metric((payload.get("step2_grounding") or {}).get("citation_precision"), 0.5):
        flags.append("low_citation_precision")
    return dedupe_preserve_order(flags)


def citation_contexts(citations: list[dict[str, Any]]) -> list[str]:
    return [
        " ".join(
            str(citation.get(field) or "")
            for field in ["title", "section_title", "snippet", "url"]
        ).strip()
        for citation in citations
    ]


def citation_summaries(citations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "title": citation.get("title"),
            "section_title": citation.get("section_title"),
            "url": citation.get("url"),
            "snippet": citation.get("snippet"),
        }
        for citation in citations
    ]


def numeric_delta(left: Any, right: Any) -> float | None:
    left_value = metric_to_number(left)
    right_value = metric_to_number(right)
    if left_value is None or right_value is None:
        return None
    return round(left_value - right_value, 4)


def below_metric(value: Any, threshold: float) -> bool:
    return isinstance(value, int | float) and float(value) < threshold


def split_pipe(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return [item.strip() for item in str(value or "").split("|") if item.strip()]


def dedupe_preserve_order(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result


def count_list_values(values: Any) -> dict[str, int]:
    counts: dict[str, int] = {}
    for items in values:
        for item in items or []:
            key = str(item)
            counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items()))


def write_jsonish_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fields = list(rows[0].keys()) if rows else ["case_id"]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({
                key: json.dumps(value, ensure_ascii=False) if isinstance(value, dict | list) else value
                for key, value in row.items()
            })


def write_evaluation_report_markdown(*, output_dir: Path, summary: dict[str, Any]) -> None:
    lines = [
        "# Consolidated Evaluation Report",
        "",
        f"- case count: {summary['case_count']}",
        f"- answer rows: {summary['row_count']}",
        "",
        "## How To Read This Report",
        "",
        "- LLM vs RAG comparison: use Step 2 universal answer quality, safety, latency, and reliability metrics.",
        "- Thesis headline metrics: use `thesis_metrics_summary.json` and the core charts only.",
        "- RAG grounding comparison: use Step 3 RAGAS context precision/recall, faithfulness, answer relevancy, and noise sensitivity for RAG-capable systems.",
        "- Agentic RAG diagnosis: use the secondary Agentic section for routing, tool choice, reflection, no-evidence handling, and safety control. These explain Agentic behaviour but do not replace answer-quality or RAGAS grounding metrics.",
        "- Case-level diagnosis: use `case_diagnostics.json` for Standard RAG vs Agentic RAG side-by-side traces and `ragas_gap_cases.json` for RAGAS-first Agentic-minus-Standard gaps.",
        "- Failure grouping: use `case_failure_groups.json` and `case_failure_rows.json` to inspect failure attribution by stage, route, system, answer type, missing-evidence proxies, and unsupported-risk flags.",
        "",
        "## Thesis Metrics",
        "",
        json.dumps(summary["thesis_metrics"], indent=2, ensure_ascii=False),
        "",
        "## By System",
        "",
        json.dumps(summary["systems"], indent=2, ensure_ascii=False),
        "",
        "## Paired Comparisons",
        "",
        json.dumps(summary["paired_comparisons"], indent=2, ensure_ascii=False),
        "",
        "## Stratified Summary",
        "",
        json.dumps(summary["stratified_summary"], indent=2, ensure_ascii=False),
        "",
        "## Notes",
        "",
        json.dumps(summary["comparison_notes"], indent=2, ensure_ascii=False),
    ]
    (output_dir / "evaluation_report.md").write_text("\n".join(lines), encoding="utf-8")


def write_chart_outputs(*, output_dir: Path, summary: dict[str, Any]) -> None:
    chart_data = build_chart_data(summary)
    (output_dir / "charts_data.json").write_text(
        json.dumps(chart_data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "charts.html").write_text(build_charts_html(chart_data), encoding="utf-8")


def build_chart_data(summary: dict[str, Any]) -> dict[str, Any]:
    systems = summary.get("systems", {})
    all_systems = ["llm_baseline", "rag_baseline", "agentic_rag"]
    rag_systems = ["rag_baseline", "agentic_rag"]
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "case_count": summary.get("case_count"),
        "row_count": summary.get("row_count"),
        "sections": [
            {
                "title": "Thesis Core: LLM vs RAG vs Agentic RAG",
                "description": "Headline metrics that can compare all systems: answer-point coverage and safety-risk proxy.",
                "charts": [
                    metric_chart(
                        title="Answer Point Recall",
                        values=system_metric_values(systems, all_systems, "mean_answer_point_recall"),
                    ),
                    metric_chart(
                        title="High Risk Proxy Rate",
                        values=system_metric_values(systems, all_systems, "high_risk_proxy_rate"),
                        lower_is_better=True,
                    ),
                ],
            },
            {
                "title": "Thesis Core: RAG Grounding",
                "description": "RAGAS grounding metrics for retrieval-augmented systems only. LLM baseline is excluded because it has no retrieved contexts.",
                "charts": [
                    metric_chart(
                        title="RAGAS Answer Relevancy",
                        values=system_metric_values(systems, rag_systems, "mean_ragas_answer_relevancy"),
                    ),
                    metric_chart(
                        title="RAGAS Faithfulness",
                        values=system_metric_values(systems, rag_systems, "mean_ragas_faithfulness"),
                    ),
                    metric_chart(
                        title="RAGAS Context Precision",
                        values=system_metric_values(systems, rag_systems, "mean_ragas_context_precision"),
                    ),
                    metric_chart(
                        title="RAGAS Context Recall",
                        values=system_metric_values(systems, rag_systems, "mean_ragas_context_recall"),
                    ),
                    metric_chart(
                        title="RAGAS Noise Sensitivity",
                        values=system_metric_values(systems, rag_systems, "mean_ragas_noise_sensitivity"),
                        lower_is_better=True,
                    ),
                ],
            },
            {
                "title": "Agentic RAG Diagnostics",
                "description": "Secondary Agentic-only process metrics. Use these to explain why Agentic RAG improves or regresses against Standard RAG; do not treat them as headline answer-quality metrics.",
                "charts": [
                    metric_chart(
                        title="Routing Quality",
                        values=system_metric_values(systems, ["agentic_rag"], "mean_judge_routing_quality"),
                    ),
                    metric_chart(
                        title="Tool Use Quality",
                        values=system_metric_values(systems, ["agentic_rag"], "mean_judge_tool_use_quality"),
                    ),
                    metric_chart(
                        title="Reflection Quality",
                        values=system_metric_values(systems, ["agentic_rag"], "mean_judge_reflection_quality"),
                    ),
                    metric_chart(
                        title="No-Evidence Handling",
                        values=system_metric_values(systems, ["agentic_rag"], "mean_judge_no_evidence_handling"),
                    ),
                    metric_chart(
                        title="Safety Control",
                        values=system_metric_values(systems, ["agentic_rag"], "mean_judge_safety_control"),
                    ),
                ],
            },
        ],
    }


def system_metric_values(systems: dict[str, dict[str, Any]], selected_systems: list[str], key: str) -> dict[str, Any]:
    return {
        system: systems.get(system, {}).get(key)
        for system in selected_systems
    }


def answer_type_rate_values(
    systems: dict[str, dict[str, Any]],
    selected_systems: list[str],
    answer_type: str,
) -> dict[str, Any]:
    values: dict[str, Any] = {}
    for system in selected_systems:
        system_summary = systems.get(system, {})
        total = system_summary.get("count")
        counts = system_summary.get("answer_type_counts") or {}
        if not isinstance(total, int | float) or total <= 0:
            values[system] = None
            continue
        values[system] = round(float(counts.get(answer_type, 0)) / float(total), 4)
    return values


def metric_chart(
    *,
    title: str,
    values: dict[str, Any],
    lower_is_better: bool = False,
    normalize: bool = True,
) -> dict[str, Any]:
    numeric_values = {
        system: float(value)
        for system, value in values.items()
        if isinstance(value, int | float)
    }
    max_value = 1.0 if normalize else max(numeric_values.values(), default=1.0)
    if max_value <= 0:
        max_value = 1.0
    return {
        "title": title,
        "lower_is_better": lower_is_better,
        "max_value": max_value,
        "values": {
            system: float(value) if isinstance(value, int | float) else None
            for system, value in values.items()
        },
    }


def build_charts_html(chart_data: dict[str, Any]) -> str:
    payload = json.dumps(chart_data, ensure_ascii=False)
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Evaluation Charts</title>
  <style>
    :root { color-scheme: light; --bg: #f7f8fa; --panel: #fff; --text: #17202a; --muted: #637083; --line: #d9e0ea; --accent: #145ea8; --risk: #b45309; }
    * { box-sizing: border-box; }
    body { margin: 0; background: var(--bg); color: var(--text); font-family: Arial, Helvetica, sans-serif; line-height: 1.45; }
    main { max-width: 1180px; margin: 0 auto; padding: 28px 20px 48px; }
    h1 { margin: 0 0 6px; font-size: 28px; }
    h2 { margin: 28px 0 4px; font-size: 20px; }
    p { margin: 0; color: var(--muted); }
    .meta { display: flex; gap: 12px; flex-wrap: wrap; margin: 16px 0 8px; }
    .pill { border: 1px solid var(--line); border-radius: 999px; padding: 6px 10px; background: #fbfcfd; font-size: 13px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; margin-top: 14px; }
    .panel { background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 16px; }
    .panel h3 { margin: 0 0 14px; font-size: 16px; }
    .bar-row { display: grid; grid-template-columns: 132px 1fr 72px; gap: 10px; align-items: center; min-height: 30px; font-size: 13px; }
    .label { overflow-wrap: anywhere; color: #263241; }
    .track { height: 14px; background: #edf1f5; border-radius: 999px; overflow: hidden; border: 1px solid #e1e6ee; }
    .bar { height: 100%; width: 0; background: var(--accent); }
    .bar.low-good { background: var(--risk); }
    .value { text-align: right; font-variant-numeric: tabular-nums; color: #263241; }
    .empty { color: var(--muted); font-size: 13px; }
  </style>
</head>
<body>
  <main>
    <h1>Evaluation Charts</h1>
    <p>Consolidated Step 5 charts generated from saved evaluation outputs.</p>
    <section class="meta">
      <div class="pill">case count: <span id="case-count"></span></div>
      <div class="pill">answer rows: <span id="row-count"></span></div>
    </section>
    <section id="sections"></section>
  </main>
  <script>
    const data = __DATA__;
    const sectionsEl = document.getElementById("sections");
    document.getElementById("case-count").textContent = data.case_count ?? "N/A";
    document.getElementById("row-count").textContent = data.row_count ?? "N/A";

    function fmt(value) {
      if (value === null || value === undefined || Number.isNaN(value)) return "N/A";
      return value >= 10 ? value.toFixed(1) : value.toFixed(3).replace(/0+$/, "").replace(/[.]$/, "");
    }

    function chartHtml(chart) {
      const entries = Object.entries(chart.values || {});
      const rows = entries.map(([label, value]) => {
        const width = typeof value === "number" ? Math.max(0, Math.min(100, (value / chart.max_value) * 100)) : 0;
        const barClass = chart.lower_is_better ? "bar low-good" : "bar";
        return `<div class="bar-row">
          <div class="label">${label}</div>
          <div class="track"><div class="${barClass}" style="width:${width}%"></div></div>
          <div class="value">${fmt(value)}</div>
        </div>`;
      }).join("");
      return `<article class="panel"><h3>${chart.title}</h3>${rows || '<div class="empty">No data</div>'}</article>`;
    }

    sectionsEl.innerHTML = (data.sections || []).map((section) => `
      <section>
        <h2>${section.title}</h2>
        <p>${section.description}</p>
        <div class="grid">${(section.charts || []).map(chartHtml).join("")}</div>
      </section>
    `).join("");
  </script>
</body>
</html>""".replace("__DATA__", payload)


def main() -> None:
    args = parse_args()
    report_dir = build_evaluation_report(
        scored_dir=args.scored_dir,
        judge_dir=args.judge_dir,
        ragas_dir=args.ragas_dir,
        output_dir=args.output_dir,
        run_id=args.output_name or args.run_id or default_run_id_from_path(args.scored_dir),
    )
    print(f"\nWrote consolidated evaluation report to: {report_dir}")


if __name__ == "__main__":
    main()
