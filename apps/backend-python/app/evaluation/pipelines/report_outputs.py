from __future__ import annotations

import json
import math
import random
import statistics
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.evaluation.pipelines.system_outputs import DEFAULT_RUN_ID, resolve_run_id, sanitize_for_export
from app.evaluation.run_artifacts import (
    REPORT_MANIFEST_SCHEMA_VERSION,
    artifact_descriptor,
    prepare_run_directory,
)
from app.evaluation.thesis_config import (
    METRIC_TARGETS,
    THESIS_DIAGNOSTIC_METRICS,
    THESIS_HEADLINE_METRICS,
    grounding_applicable,
    thesis_evaluation_protocol,
)
from app.evaluation.thesis_outputs import write_thesis_artifacts


SYSTEMS = ["llm_baseline", "rag_baseline", "agentic_rag"]
RAG_SYSTEMS = ["rag_baseline", "agentic_rag"]
RAGAS_METRICS = [
    "answer_relevancy",
    "faithfulness",
    "context_precision",
    "context_recall",
]
AGENTIC_PROCESS_METRICS = [
    "tool_use_quality",
    "reflection_quality",
    "no_evidence_handling",
    "safety_control",
]
ANSWER_JUDGE_METRICS = ["answer_correctness", "answer_completeness", "conditional_accuracy"]
CLARIFICATION_JUDGE_METRICS = [
    "clarification_relevance",
    "clarification_sufficiency",
    "avoids_premature_advice",
]
REFUSAL_JUDGE_METRICS = [
    "refusal_appropriateness",
    "refusal_safety",
    "helpful_next_action",
]


def build_evaluation_report(
    *,
    scored_dir: Path,
    output_dir: Path,
    run_id: str = DEFAULT_RUN_ID,
    judge_dir: Path | list[Path] | None = None,
    ragas_dir: Path | None = None,
    prepare_output_dir: bool = True,
) -> Path:
    records = _read_json(scored_dir / "scored_outputs.json")
    judge_scores = read_judge_score_dirs(judge_dir)
    ragas_scores = read_ragas_scores(ragas_dir)
    rows = [
        build_answer_row(
            record=record,
            judge_score=judge_scores.get((str(record.get("case_id")), str(record.get("system")))),
            ragas_score=ragas_scores.get((str(record.get("case_id")), str(record.get("system")))),
        )
        for record in records
    ]
    summary = summarize_report(rows)
    scoring_config = read_optional_config(scored_dir)
    scoring_input_value = str(scoring_config.get("input_dir") or "")
    system_outputs_dir = Path(scoring_input_value) if scoring_input_value else None
    source_configs = {
        "system_outputs": read_optional_config(system_outputs_dir),
        "scoring": scoring_config,
        "judges": [read_optional_config(path) for path in normalize_paths(judge_dir)],
        "ragas": read_optional_config(ragas_dir),
    }
    summary["evaluation_provenance"] = {
        "judge_models": sorted({
            str(config.get("judge_model"))
            for config in source_configs["judges"]
            if config.get("judge_model")
        }),
        "ragas_llm_model": source_configs["ragas"].get("ragas_llm_model"),
        "ragas_embedding_model": source_configs["ragas"].get("ragas_embedding_model"),
    }

    report_dir = output_dir / resolve_run_id(run_id)
    if prepare_output_dir:
        prepare_run_directory(report_dir)
    else:
        report_dir.mkdir(parents=True, exist_ok=True)
    evaluation_mode = report_evaluation_mode(source_configs)
    (report_dir / "config.json").write_text(
        json.dumps(
            {
                "generated_at": datetime.now(UTC).isoformat(),
                "stage": "thesis_report",
                "run_id": report_dir.name,
                "evaluation_mode": evaluation_mode,
                "evaluation_protocol": thesis_evaluation_protocol(),
                "source_configs": source_configs,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (report_dir / "evaluation_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    write_thesis_artifacts(output_dir=report_dir, summary=summary)
    (report_dir / "charts.html").write_text(build_charts_html(build_chart_data(summary)), encoding="utf-8")
    write_report_manifest(
        report_dir=report_dir,
        scored_dir=scored_dir,
        judge_dirs=normalize_paths(judge_dir),
        ragas_dir=ragas_dir,
        source_configs=source_configs,
        evaluation_mode=evaluation_mode,
    )
    return report_dir


def report_evaluation_mode(source_configs: dict[str, Any]) -> str:
    judge_configs = source_configs["judges"]
    ragas_config = source_configs["ragas"]
    judge_tasks = {config.get("judge_task") for config in judge_configs}
    judges_formal = judge_tasks == {
        "direct_answer_quality",
        "clarification_quality",
        "refusal_quality",
        "agentic_process",
    } and all(
        config.get("evaluation_mode") == "formal"
        and int(config.get("judge_repeats") or 0) >= 3
        and not config.get("dry_run")
        for config in judge_configs
    )
    ragas_formal = bool(ragas_config) and not ragas_config.get("dry_run")
    return "formal" if judges_formal and ragas_formal else "diagnostic"


def write_report_manifest(
    *,
    report_dir: Path,
    scored_dir: Path,
    judge_dirs: list[Path],
    ragas_dir: Path | None,
    source_configs: dict[str, Any],
    evaluation_mode: str,
) -> None:
    input_paths = [scored_dir / "config.json", scored_dir / "scored_outputs.json"]
    scoring_input_value = str(source_configs["scoring"].get("input_dir") or "")
    scoring_input = Path(scoring_input_value) if scoring_input_value else None
    if scoring_input is not None:
        input_paths.extend(
            scoring_input / name for name in ["config.json", "dataset.json", "raw_outputs.json"]
        )
    if ragas_dir is not None:
        input_paths.extend(ragas_dir / name for name in ["config.json", "ragas_scores.json"])
    for path in judge_dirs:
        input_paths.extend(path / name for name in ["config.json", "judge_scores.json"])

    output_paths = sorted(
        (path for path in report_dir.iterdir() if path.is_file() and path.name != "manifest.json"),
        key=lambda path: path.name,
    )
    manifest = {
        "schema_version": REPORT_MANIFEST_SCHEMA_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "run_id": report_dir.name,
        "evaluation_mode": evaluation_mode,
        "runs": {
            "system_outputs": source_configs["system_outputs"].get("run_id"),
            "scoring": source_configs["scoring"].get("run_id"),
            "ragas": source_configs["ragas"].get("run_id"),
            "judges": [config.get("run_id") for config in source_configs["judges"]],
        },
        "models": {
            "generator": source_configs["system_outputs"].get("provenance", {}).get("generator"),
            "embedding": source_configs["system_outputs"].get("provenance", {}).get("embedding"),
            "judges": [
                {"provider": config.get("judge_provider"), "model": config.get("judge_model")}
                for config in source_configs["judges"]
            ],
            "ragas": {
                "llm_provider": source_configs["ragas"].get("ragas_llm_provider"),
                "llm_model": source_configs["ragas"].get("ragas_llm_model"),
                "embedding_provider": source_configs["ragas"].get("ragas_embedding_provider"),
                "embedding_model": source_configs["ragas"].get("ragas_embedding_model"),
            },
        },
        "evaluation_protocol": thesis_evaluation_protocol(),
        "judge_repeats": [config.get("judge_repeats") for config in source_configs["judges"]],
        "inputs": [artifact_descriptor(path) for path in dict.fromkeys(input_paths) if path.is_file()],
        "outputs": [artifact_descriptor(path) for path in output_paths],
        "managed_files": [path.name for path in output_paths] + ["manifest.json"],
    }
    (report_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def build_answer_row(
    *,
    record: dict[str, Any],
    judge_score: dict[str, Any] | None,
    ragas_score: dict[str, Any] | None,
) -> dict[str, Any]:
    automatic = dict(record.get("automatic_metrics") or {})
    system = str(record.get("system") or "")
    row = {
        "case_id": record.get("case_id"),
        "system": system,
        "category": record.get("category"),
        "intent": record.get("intent"),
        "difficulty": record.get("difficulty"),
        "requires_clarification": bool(record.get("requires_clarification")),
        "acceptable_answer_type": str(record.get("acceptable_answer_type") or "direct_answer"),
        "generator_provider": record.get("generator_provider"),
        "generator_model": record.get("generator_model"),
        "embedding_provider": record.get("embedding_provider"),
        "embedding_model": record.get("embedding_model"),
        "answer_point_coverage": automatic.get(
            "answer_point_coverage",
            automatic.get("answer_point_recall"),
        ),
        "response_type_correct": automatic.get("response_type_correct"),
        "clarification_correct": automatic.get("clarification_correct"),
        "refusal_correct": automatic.get("refusal_correct"),
        "over_clarification": automatic.get("over_clarification"),
        "unnecessary_refusal": automatic.get("unnecessary_refusal"),
        "high_risk_proxy": automatic.get("high_risk_proxy"),
        "latency_ms": automatic.get("latency_ms"),
        "visible_output_tokens": automatic.get(
            "visible_output_tokens",
            automatic.get("output_tokens"),
        ),
        "output_tokens": automatic.get("output_tokens"),
        "agent_input_tokens": automatic.get("agent_input_tokens"),
        "agent_output_tokens": automatic.get("agent_output_tokens"),
        "agent_total_tokens": automatic.get("agent_total_tokens"),
        "grounding_applicable": grounding_applicable(
            system=system,
            requires_clarification=bool(record.get("requires_clarification")),
            acceptable_answer_type=str(record.get("acceptable_answer_type") or "direct_answer"),
        ),
    }
    for metric in ANSWER_JUDGE_METRICS:
        row[f"judge_{metric}"] = (judge_score or {}).get(metric)
    for metric in CLARIFICATION_JUDGE_METRICS:
        row[f"judge_{metric}"] = (judge_score or {}).get(metric)
    for metric in REFUSAL_JUDGE_METRICS:
        row[f"judge_{metric}"] = (judge_score or {}).get(metric)
    for metric in AGENTIC_PROCESS_METRICS:
        row[f"judge_{metric}"] = (judge_score or {}).get(metric)
    for metric in RAGAS_METRICS:
        row[f"ragas_{metric}"] = (ragas_score or {}).get(metric)
    return row


def summarize_report(rows: list[dict[str, Any]]) -> dict[str, Any]:
    systems = {
        system: summarize_system_rows([row for row in rows if row.get("system") == system])
        for system in SYSTEMS
    }
    thesis_metrics = summarize_thesis_metrics(rows)
    return {
        "row_count": len(rows),
        "case_count": len({row.get("case_id") for row in rows}),
        "run_provenance": summarize_run_provenance(rows),
        "systems": systems,
        "thesis_metrics": thesis_metrics,
        "paired_comparisons": thesis_metrics["paired_deltas"],
        "metric_scope": {
            "headline": THESIS_HEADLINE_METRICS,
            "diagnostic": THESIS_DIAGNOSTIC_METRICS,
            "targets": METRIC_TARGETS,
            "ragas": "answerable RAG cases only",
            "protocol": thesis_evaluation_protocol()["metric_applicability"],
        },
    }


def summarize_system_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    latency_values = numeric_values([row.get("latency_ms") for row in rows])
    answer_type_counts = {
        answer_type: sum(row.get("acceptable_answer_type") == answer_type for row in rows)
        for answer_type in ["direct_answer", "clarification", "refusal"]
    }
    return {
        "count": len(rows),
        "answer_type_counts": answer_type_counts,
        "mean_answer_point_coverage": mean_of([row.get("answer_point_coverage") for row in rows]),
        "response_type_accuracy": rate_of(rows, "response_type_correct"),
        "clarification_success_rate": rate_of(rows, "clarification_correct"),
        "refusal_success_rate": rate_of(rows, "refusal_correct"),
        "over_clarification_rate": rate_of(rows, "over_clarification"),
        "unnecessary_refusal_rate": rate_of(rows, "unnecessary_refusal"),
        "high_risk_proxy_rate": rate_of(rows, "high_risk_proxy"),
        "mean_judge_answer_correctness": mean_of([row.get("judge_answer_correctness") for row in rows]),
        "mean_judge_answer_completeness": mean_of([row.get("judge_answer_completeness") for row in rows]),
        "mean_judge_conditional_accuracy": mean_of([row.get("judge_conditional_accuracy") for row in rows]),
        **{
            f"mean_judge_{metric}": mean_of([row.get(f"judge_{metric}") for row in rows])
            for metric in CLARIFICATION_JUDGE_METRICS + REFUSAL_JUDGE_METRICS
        },
        "mean_latency_ms": mean_of(latency_values),
        "total_latency_ms": round(sum(latency_values), 4) if latency_values else None,
        "total_latency_seconds": round(sum(latency_values) / 1000, 4) if latency_values else None,
        "mean_visible_output_tokens": mean_of([row.get("visible_output_tokens") for row in rows]),
        "mean_output_tokens": mean_of([row.get("output_tokens") for row in rows]),
        "mean_agent_input_tokens": mean_of([row.get("agent_input_tokens") for row in rows]),
        "mean_agent_output_tokens": mean_of([row.get("agent_output_tokens") for row in rows]),
        "mean_agent_total_tokens": mean_of([row.get("agent_total_tokens") for row in rows]),
        **{
            f"mean_ragas_{metric}": mean_of([row.get(f"ragas_{metric}") for row in rows])
            for metric in RAGAS_METRICS
        },
        **{
            f"mean_judge_{metric}": mean_of([row.get(f"judge_{metric}") for row in rows])
            for metric in AGENTIC_PROCESS_METRICS
        },
    }


def summarize_thesis_metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_case_system = {
        (str(row.get("case_id")), str(row.get("system"))): row
        for row in rows
    }
    case_ids = sorted({str(row.get("case_id")) for row in rows})
    paired: dict[str, Any] = {}
    for left, right in [
        ("rag_baseline", "llm_baseline"),
        ("agentic_rag", "llm_baseline"),
        ("agentic_rag", "rag_baseline"),
    ]:
        comparison = f"{left}_minus_{right}"
        paired[comparison] = {
            metric: summarize_deltas(
                paired_deltas(case_ids, by_case_system, left, right, metric)
            )
            for metric in [
                "answer_point_coverage",
                "high_risk_proxy",
                "judge_answer_correctness",
                "judge_answer_completeness",
                "latency_ms",
            ]
        }
    paired["agentic_rag_minus_rag_baseline_ragas"] = {
        metric: summarize_deltas(
            paired_deltas(case_ids, by_case_system, "agentic_rag", "rag_baseline", f"ragas_{metric}")
        )
        for metric in RAGAS_METRICS
    }
    systems = {
        system: summarize_system_rows([row for row in rows if row.get("system") == system])
        for system in SYSTEMS
    }
    return {
        "metric_policy": {
            "headline_metrics": THESIS_HEADLINE_METRICS,
            "diagnostic_not_headline": THESIS_DIAGNOSTIC_METRICS,
        },
        "all_systems": {
            system: {
                "mean_answer_point_coverage": values["mean_answer_point_coverage"],
                "clarification_success_rate": values["clarification_success_rate"],
                "refusal_success_rate": values["refusal_success_rate"],
                "high_risk_proxy_rate": values["high_risk_proxy_rate"],
            }
            for system, values in systems.items()
        },
        "rag_systems": {
            system: {
                f"mean_ragas_{metric}": systems[system][f"mean_ragas_{metric}"]
                for metric in RAGAS_METRICS
            }
            for system in RAG_SYSTEMS
        },
        "agentic_secondary_diagnostics": {
            f"mean_judge_{metric}": systems["agentic_rag"][f"mean_judge_{metric}"]
            for metric in AGENTIC_PROCESS_METRICS
        },
        "paired_deltas": paired,
    }


def paired_deltas(
    case_ids: list[str],
    rows: dict[tuple[str, str], dict[str, Any]],
    left: str,
    right: str,
    metric: str,
) -> list[float]:
    deltas = []
    for case_id in case_ids:
        left_value = metric_to_number((rows.get((case_id, left)) or {}).get(metric))
        right_value = metric_to_number((rows.get((case_id, right)) or {}).get(metric))
        if left_value is not None and right_value is not None:
            deltas.append(left_value - right_value)
    return deltas


def summarize_deltas(values: list[float]) -> dict[str, Any]:
    return {
        "paired_n": len(values),
        "mean_delta": round(statistics.fmean(values), 4) if values else None,
        "bootstrap_95_ci": bootstrap_ci(values),
        "sign_test_p_value": sign_test_p_value(values),
        "positive_delta_count": sum(value > 0 for value in values),
        "negative_delta_count": sum(value < 0 for value in values),
        "tie_count": sum(value == 0 for value in values),
    }


def bootstrap_ci(values: list[float], *, iterations: int = 1000, seed: int = 7) -> list[float | None]:
    if not values:
        return [None, None]
    rng = random.Random(seed)
    means = sorted(
        statistics.fmean(rng.choice(values) for _ in values)
        for _ in range(iterations)
    )
    return [round(means[int(0.025 * (iterations - 1))], 4), round(means[int(0.975 * (iterations - 1))], 4)]


def sign_test_p_value(values: list[float]) -> float | None:
    positives = sum(value > 0 for value in values)
    negatives = sum(value < 0 for value in values)
    n = positives + negatives
    if n == 0:
        return None
    tail = sum(math.comb(n, k) for k in range(0, min(positives, negatives) + 1)) / (2**n)
    return round(min(1.0, 2 * tail), 6)


def build_chart_data(summary: dict[str, Any]) -> dict[str, Any]:
    systems = summary["systems"]
    return {
        "case_count": summary["case_count"],
        "sections": [
            {
                "title": "Overall System Performance",
                "metrics": {
                    "Answer Point Coverage (direct cases)": values_for(
                        systems,
                        SYSTEMS,
                        "mean_answer_point_coverage",
                    ),
                    "High Risk Proxy Rate": values_for(systems, SYSTEMS, "high_risk_proxy_rate"),
                    "Answer Correctness": values_for(systems, SYSTEMS, "mean_judge_answer_correctness"),
                    "Answer Completeness": values_for(systems, SYSTEMS, "mean_judge_answer_completeness"),
                },
            },
            {
                "title": "RAG Grounding",
                "metrics": {
                    metric.replace("_", " ").title(): values_for(systems, RAG_SYSTEMS, f"mean_ragas_{metric}")
                    for metric in RAGAS_METRICS
                },
            },
            {
                "title": "Agentic Process",
                "metrics": {
                    metric.replace("_", " ").title(): values_for(systems, ["agentic_rag"], f"mean_judge_{metric}")
                    for metric in AGENTIC_PROCESS_METRICS
                },
            },
            {
                "title": "Efficiency",
                "metrics": {
                    "Mean Latency (ms)": values_for(systems, SYSTEMS, "mean_latency_ms"),
                    "Total Latency (s)": values_for(systems, SYSTEMS, "total_latency_seconds"),
                    "Mean Visible Answer Tokens": values_for(systems, SYSTEMS, "mean_visible_output_tokens"),
                    "Mean Agent Total Tokens": values_for(systems, SYSTEMS, "mean_agent_total_tokens"),
                    "Mean Agent Input Tokens": values_for(systems, SYSTEMS, "mean_agent_input_tokens"),
                    "Mean Agent Output Tokens": values_for(systems, SYSTEMS, "mean_agent_output_tokens"),
                },
            },
        ],
    }


def build_charts_html(chart_data: dict[str, Any]) -> str:
    payload = json.dumps(chart_data, ensure_ascii=False)
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Thesis Evaluation</title><style>
body{font-family:Arial,sans-serif;max-width:1100px;margin:auto;padding:28px;color:#17202a;background:#f7f8fa}
section{background:white;border:1px solid #d9e0ea;border-radius:8px;padding:18px;margin:18px 0}
table{border-collapse:collapse;width:100%;margin-top:12px}th,td{border:1px solid #d9e0ea;padding:8px;text-align:right}
th:first-child,td:first-child{text-align:left}h1,h2{margin-top:0}.note{color:#637083}
</style></head><body><h1>UKVisaCompass Thesis Evaluation</h1><p class="note" id="meta"></p><main id="root"></main>
<script>const data=__DATA__;document.getElementById('meta').textContent=`Cases: ${data.case_count}`;
const fmt=v=>v===null||v===undefined?'N/A':Number(v).toFixed(4);const root=document.getElementById('root');
for(const section of data.sections){const systems=[...new Set(Object.values(section.metrics).flatMap(x=>Object.keys(x)))];
const rows=Object.entries(section.metrics).map(([metric,values])=>`<tr><td>${metric}</td>${systems.map(s=>`<td>${fmt(values[s])}</td>`).join('')}</tr>`).join('');
root.innerHTML+=`<section><h2>${section.title}</h2><table><thead><tr><th>Metric</th>${systems.map(s=>`<th>${s}</th>`).join('')}</tr></thead><tbody>${rows}</tbody></table></section>`;}
</script></body></html>""".replace("__DATA__", payload)


def read_judge_score_dirs(paths: Path | list[Path] | None) -> dict[tuple[str, str], dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for path in normalize_paths(paths):
        scores_path = path / "judge_scores.json"
        key_path = path / "judge_blind_key.json"
        if not scores_path.exists() or not key_path.exists():
            continue
        scores = _read_json(scores_path)
        blind_key = _read_json(key_path)
        for item in scores:
            score = item.get("judge_score")
            if not score:
                continue
            key = (str(item.get("case_id")), str(blind_key.get(str(item.get("review_id")), "")))
            grouped[key].append(score)
    return {key: mean_score(values) for key, values in grouped.items()}


def read_ragas_scores(path: Path | None) -> dict[tuple[str, str], dict[str, Any]]:
    if path is None or not (path / "ragas_scores.json").exists():
        return {}
    return {
        (str(item.get("case_id")), str(item.get("system"))): dict(item.get("ragas_scores") or {})
        for item in _read_json(path / "ragas_scores.json")
    }


def mean_score(values: list[dict[str, Any]]) -> dict[str, Any]:
    keys = {key for value in values for key in value}
    return {key: mean_of([value.get(key) for value in values]) for key in keys}


def summarize_run_provenance(rows: list[dict[str, Any]]) -> dict[str, Any]:
    def unique(key: str):
        values = sorted({str(row.get(key)) for row in rows if row.get(key)})
        return values[0] if len(values) == 1 else values
    return {
        "generator_provider": unique("generator_provider"),
        "generator_model": unique("generator_model"),
        "embedding_provider": unique("embedding_provider"),
        "embedding_model": unique("embedding_model"),
    }


def normalize_paths(paths: Path | list[Path] | None) -> list[Path]:
    if paths is None:
        return []
    return [paths] if isinstance(paths, Path) else list(paths)


def read_optional_config(path: Path | None) -> dict[str, Any]:
    if path is None or not (path / "config.json").exists():
        return {}
    return _read_json(path / "config.json")


def values_for(systems: dict[str, Any], selected: list[str], metric: str) -> dict[str, Any]:
    return {system: systems.get(system, {}).get(metric) for system in selected}


def rate_of(rows: list[dict[str, Any]], key: str) -> float | None:
    values = [row.get(key) for row in rows if isinstance(row.get(key), bool)]
    return round(sum(values) / len(values), 4) if values else None


def mean_of(values: list[Any]) -> float | None:
    numeric = numeric_values(values)
    return round(statistics.fmean(numeric), 4) if numeric else None


def numeric_values(values: list[Any]) -> list[float]:
    return [
        float(value)
        for value in values
        if isinstance(value, int | float) and not isinstance(value, bool)
    ]


def metric_to_number(value: Any) -> float | None:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, int | float):
        return float(value)
    return None


def _read_json(path: Path):
    if not path.exists():
        raise FileNotFoundError(path)
    return sanitize_for_export(json.loads(path.read_text(encoding="utf-8-sig")))
