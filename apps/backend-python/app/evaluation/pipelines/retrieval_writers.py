from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.evaluation.thesis_config import THESIS_RETRIEVAL_METRICS, thesis_evaluation_protocol
from app.evaluation.pipelines.retrieval_strategies import STRATEGY_DEFINITIONS

TABLE_FIELDS = [
    "strategy",
    "count",
    "scored_count",
    "mean_hit_at_5",
    "mean_recall_at_5",
    "mean_recall_at_10",
    "mean_mrr_at_10",
    "mean_ndcg_at_10",
    "mean_precision_at_5",
    "mean_precision_at_10",
]
MARKDOWN_BEST_METRICS = [
    "mean_hit_at_5",
    "mean_recall_at_5",
    "mean_recall_at_10",
    "mean_mrr_at_10",
    "mean_ndcg_at_10",
]


def summarize_retrieval_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    by_strategy: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        by_strategy[str(record.get("strategy") or "unknown")].append(dict(record.get("metrics") or {}))
    metric_names = sorted({metric for rows in by_strategy.values() for row in rows for metric in row})
    return {
        "score_scale": "0_to_1",
        "record_count": len(records),
        "strategy_count": len(by_strategy),
        "strategy_differentiation": summarize_strategy_differentiation(records),
        "systems": {
            strategy: {
                "count": len(rows),
                "scored_count": sum(
                    1
                    for row in rows
                    if isinstance(row.get("hit_at_5"), int | float)
                    and not isinstance(row.get("hit_at_5"), bool)
                ),
                **{f"mean_{metric}": mean_metric(rows, metric) for metric in metric_names},
            }
            for strategy, rows in sorted(by_strategy.items())
        },
    }


def mean_metric(rows: list[dict[str, Any]], metric: str) -> float | None:
    values = [
        float(row[metric])
        for row in rows
        if isinstance(row.get(metric), int | float) and not isinstance(row.get(metric), bool)
    ]
    return round(sum(values) / len(values), 4) if values else None


def summarize_strategy_differentiation(records: list[dict[str, Any]]) -> dict[str, Any]:
    by_case: dict[str, dict[str, list[str]]] = defaultdict(dict)
    for record in records:
        case_id = str(record.get("case_id") or "")
        strategy = str(record.get("strategy") or "")
        if not case_id or not strategy:
            continue
        by_case[case_id][strategy] = candidate_signature(record.get("candidates") or [])

    strategy_names = sorted({str(record.get("strategy") or "") for record in records if record.get("strategy")})
    pairs: dict[str, Any] = {}
    for left_index, left in enumerate(strategy_names):
        for right in strategy_names[left_index + 1:]:
            comparable = [
                case_rows
                for case_rows in by_case.values()
                if left in case_rows and right in case_rows
            ]
            if not comparable:
                continue
            identical = sum(case_rows[left] == case_rows[right] for case_rows in comparable)
            pairs[f"{left}_vs_{right}"] = {
                "case_count": len(comparable),
                "identical_top_k_count": identical,
                "identical_top_k_rate": round(identical / len(comparable), 4),
            }
    return {
        "note": "Pairwise exact top-k candidate signature equality. A high identical_top_k_rate means the named strategies are not materially different on those cases.",
        "pairs": pairs,
    }


def candidate_signature(candidates: list[dict[str, Any]]) -> list[str]:
    return [
        str(candidate.get("chunk_id") or candidate.get("url") or "")
        for candidate in candidates
    ]


def write_retrieval_outputs(
    *,
    output_dir: Path,
    cases_path: Path,
    records: list[dict[str, Any]],
    strategies: list[str],
    top_k: int,
    knowledge_base_id: str | None,
    category_mode: str,
    agentic_outputs_path: Path | None = None,
) -> None:
    summary = summarize_retrieval_records(records)
    config = {
        "generated_at": datetime.now(UTC).isoformat(),
        "stage": "retrieval_only_evaluation",
        "cases_path": str(cases_path),
        "strategies": strategies,
        "strategy_definitions": {
            strategy: STRATEGY_DEFINITIONS.get(strategy, "Custom retrieval strategy.")
            for strategy in strategies
        },
        "top_k": top_k,
        "knowledge_base_id": knowledge_base_id,
        "category_mode": category_mode,
        "agentic_outputs_path": str(agentic_outputs_path) if agentic_outputs_path else None,
        "metrics": THESIS_RETRIEVAL_METRICS,
        "metric_applicability": thesis_evaluation_protocol()["metric_applicability"]["retrieval_only"],
        "precision_policy": thesis_evaluation_protocol()["metric_applicability"]["retrieval_precision"],
        "evaluation_protocol": thesis_evaluation_protocol(),
        "note": "Retrieval-only IR metrics over fixed evaluation cases. Headline metrics use strict gold_sources. P@k is diagnostic unless retrieval_relevant_sources are annotated.",
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    (output_dir / "retrieval_scores.json").write_text(
        json.dumps(records, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "retrieval_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    write_retrieval_table(output_dir / "thesis_table_retrieval.csv", summary)
    (output_dir / "retrieval_tables.md").write_text(
        retrieval_tables_markdown(summary),
        encoding="utf-8",
    )


def write_retrieval_table(path: Path, summary: dict[str, Any]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=TABLE_FIELDS)
        writer.writeheader()
        for strategy, values in (summary.get("systems") or {}).items():
            writer.writerow({
                "strategy": strategy,
                **{field: values.get(field) for field in TABLE_FIELDS if field != "strategy"},
            })


def retrieval_tables_markdown(summary: dict[str, Any]) -> str:
    lines = [
        "# Retrieval-Only Evaluation Tables",
        "",
        "## Table 1. Retrieval baseline performance",
        "",
        "Headline metrics use strict `gold_sources`: Hit@5, Recall@5/10, MRR@10, and nDCG@10. The best results are in bold.",
        "",
        "| strategy | cases | scored cases | Hit@5 | R@5 | R@10 | MRR@10 | nDCG@10 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    systems = summary.get("systems") or {}
    best = best_metric_values(systems, MARKDOWN_BEST_METRICS)
    for strategy, values in systems.items():
        lines.append(
            "| {strategy} | {count} | {scored_count} | {hit5} | {r5} | {r10} | {mrr10} | {ndcg10} |".format(
                strategy=strategy,
                count=values.get("count"),
                scored_count=values.get("scored_count"),
                hit5=format_metric(values.get("mean_hit_at_5"), best=best.get("mean_hit_at_5")),
                r5=format_metric(values.get("mean_recall_at_5"), best=best.get("mean_recall_at_5")),
                r10=format_metric(values.get("mean_recall_at_10"), best=best.get("mean_recall_at_10")),
                mrr10=format_metric(values.get("mean_mrr_at_10"), best=best.get("mean_mrr_at_10")),
                ndcg10=format_metric(values.get("mean_ndcg_at_10"), best=best.get("mean_ndcg_at_10")),
            )
        )
    lines.extend(
        [
            "",
            "P@5/P@10 are still exported in `thesis_table_retrieval.csv`, but they are diagnostic for the current sparse `gold_sources` dataset. Treat P@k as a headline metric only after annotating `retrieval_relevant_sources` with multiple relevant GOV.UK sources per case.",
            "",
            "## Table 2. Strategy differentiation diagnostics",
            "",
            "This table checks whether named retrieval strategies actually return different top-k candidate lists.",
            "",
            "| strategy pair | comparable cases | identical top-k rate |",
            "| --- | ---: | ---: |",
            *strategy_differentiation_rows(summary),
            "",
            "These metrics evaluate retrieval before answer generation. They are separate from RAGAS, which evaluates final answer grounding against provided contexts.",
            "",
        ]
    )
    return "\n".join(lines)


def strategy_differentiation_rows(summary: dict[str, Any]) -> list[str]:
    pairs = ((summary.get("strategy_differentiation") or {}).get("pairs") or {})
    if not pairs:
        return ["| N/A | N/A | N/A |"]
    return [
        "| {pair} | {case_count} | {rate} |".format(
            pair=pair,
            case_count=values.get("case_count"),
            rate=format_metric(values.get("identical_top_k_rate")),
        )
        for pair, values in pairs.items()
    ]


def best_metric_values(systems: dict[str, Any], metric_names: list[str]) -> dict[str, float]:
    best: dict[str, float] = {}
    for metric_name in metric_names:
        values = [
            float(values.get(metric_name))
            for values in systems.values()
            if isinstance(values.get(metric_name), int | float)
            and not isinstance(values.get(metric_name), bool)
        ]
        if values:
            best[metric_name] = max(values)
    return best


def format_metric(value: Any, *, best: float | None = None) -> str:
    if isinstance(value, int | float) and not isinstance(value, bool):
        formatted = f"{float(value):.4f}"
        if best is not None and math.isclose(float(value), best, rel_tol=0.0, abs_tol=0.00005):
            return f"**{formatted}**"
        return formatted
    return "N/A"
