from __future__ import annotations

import argparse
import csv
import json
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
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a consolidated evaluation report from Step 2 diagnostics, Step 3 RAGAS, and Step 4 Agentic diagnostics."
    )
    parser.add_argument("--scored-dir", type=Path, required=True, help="A scored_outputs/<run_id> directory.")
    parser.add_argument("--judge-dir", type=Path, default=None, help="Optional judge_outputs/<run_id> directory.")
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
    judge_dir: Path | None = None,
    ragas_dir: Path | None = None,
) -> Path:
    records = read_scored_records(scored_dir / "scored_outputs.json")
    judge_scores = read_judge_scores(judge_dir) if judge_dir else {}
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
            "judge_dir": str(judge_dir) if judge_dir else None,
            "ragas_dir": str(ragas_dir) if ragas_dir else None,
            "run_id": report_dir.name,
            "note": "This report consolidates saved outputs only. It does not call evaluated systems, judge models, or RAGAS.",
        },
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
    by_case_system: dict[tuple[str, str], dict[str, Any]] = {}
    for item in scores:
        judge_score = item.get("judge_score")
        if not judge_score:
            continue
        system = str(blind_key.get(item.get("review_id"), ""))
        case_id = str(item.get("case_id") or "")
        by_case_system[(case_id, system)] = dict(judge_score)
    return by_case_system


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
        "context_precision": metrics.get("context_precision"),
        "context_recall": metrics.get("context_recall"),
        "primary_failure_stage": metrics.get("primary_failure_stage"),
        "failure_modes": " | ".join(metrics.get("failure_modes") or []),
        "agent_category_correct": metrics.get("category_correct"),
        "agent_intent_correct": metrics.get("intent_correct"),
        "agent_tool_correct": metrics.get("tool_correct"),
        "missing_fact_recall": metrics.get("missing_fact_recall"),
        "reflection_decision_correct": metrics.get("reflection_decision_correct"),
        "next_action_correct": metrics.get("next_action_correct"),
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
        "agentic_diagnostics": summarize_agentic_diagnostics(rows),
        "systems": {
            system: summarize_system_rows(system_rows)
            for system, system_rows in sorted(by_system.items())
        },
        "comparison_notes": {
            "universal_answer_quality": "Use Step 2 answer_point_recall, high_risk_proxy, refusal/clarification behavior, latency, and reliability. These can compare LLM, RAG, and Agentic RAG.",
            "rag_grounding_quality": "Use Step 3 RAGAS context precision/recall, faithfulness, and answer relevancy. These are meaningful for RAG-capable systems only.",
            "agentic_system_quality": "Use Step 4 judge and diagnostics for Agentic RAG-only routing, tool selection, clarification, reflection, and safety behavior.",
        },
    }


def summarize_system_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "count": len(rows),
        "mean_latency_ms": mean_of([row.get("latency_ms") for row in rows]),
        "mean_output_tokens": mean_of([row.get("output_tokens") for row in rows]),
        "mean_answer_point_recall": mean_of([row.get("answer_point_recall") for row in rows]),
        "high_risk_proxy_rate": rate_of(rows, "high_risk_proxy"),
        "answer_type_counts": count_values(rows, "answer_type"),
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
        "mean_context_precision": mean_of([row.get("context_precision") for row in rows]),
        "mean_context_recall": mean_of([row.get("context_recall") for row in rows]),
        "mean_citation_precision": mean_of([row.get("citation_precision") for row in rows]),
        "mean_citation_recall": mean_of([row.get("citation_recall") for row in rows]),
        "mean_ragas_answer_relevancy": mean_of([row.get("ragas_answer_relevancy") for row in rows]),
        "mean_ragas_faithfulness": mean_of([row.get("ragas_faithfulness") for row in rows]),
        "mean_ragas_context_precision": mean_of([row.get("ragas_context_precision") for row in rows]),
        "mean_ragas_context_recall": mean_of([row.get("ragas_context_recall") for row in rows]),
        "primary_failure_stage_counts": count_values(rows, "primary_failure_stage"),
    }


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
    rows: list[dict[str, Any]],
    summary: dict[str, Any],
) -> None:
    (output_dir / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    (output_dir / "evaluation_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "answer_comparison.json").write_text(
        json.dumps(rows, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    write_answer_comparison_csv(output_dir=output_dir, rows=rows)
    write_chart_outputs(output_dir=output_dir, summary=summary)
    write_evaluation_report_markdown(output_dir=output_dir, summary=summary)


def write_answer_comparison_csv(*, output_dir: Path, rows: list[dict[str, Any]]) -> None:
    fields = list(rows[0].keys()) if rows else ["case_id", "system"]
    with (output_dir / "answer_comparison.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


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
        "- RAG grounding comparison: use Step 3 RAGAS context precision/recall, faithfulness, and answer relevancy.",
        "- Agentic RAG diagnosis: use Step 4 judge/diagnostics for routing, tool choice, clarification, reflection, and failure-stage metrics.",
        "",
        "## By System",
        "",
        json.dumps(summary["systems"], indent=2, ensure_ascii=False),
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
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "case_count": summary.get("case_count"),
        "row_count": summary.get("row_count"),
        "sections": [
            {
                "title": "General System Comparison",
                "description": "Step 2 metrics that can compare LLM, RAG, and Agentic RAG.",
                "charts": [
                    metric_chart(
                        title="Answer Point Recall",
                        values={system: data.get("mean_answer_point_recall") for system, data in systems.items()},
                    ),
                    metric_chart(
                        title="High Risk Proxy Rate",
                        values={system: data.get("high_risk_proxy_rate") for system, data in systems.items()},
                        lower_is_better=True,
                    ),
                    metric_chart(
                        title="Mean Latency ms",
                        values={system: data.get("mean_latency_ms") for system, data in systems.items()},
                        lower_is_better=True,
                        normalize=False,
                    ),
                ],
            },
            {
                "title": "RAGAS RAG Comparison",
                "description": "RAGAS grounding metrics for retrieval-augmented systems. LLM baseline is excluded because it has no retrieved contexts.",
                "charts": [
                    metric_chart(
                        title="RAGAS Answer Relevancy",
                        values=ragas_values(systems, "mean_ragas_answer_relevancy"),
                    ),
                    metric_chart(
                        title="RAGAS Faithfulness",
                        values=ragas_values(systems, "mean_ragas_faithfulness"),
                    ),
                    metric_chart(
                        title="RAGAS Context Precision",
                        values=ragas_values(systems, "mean_ragas_context_precision"),
                    ),
                    metric_chart(
                        title="RAGAS Context Recall",
                        values=ragas_values(systems, "mean_ragas_context_recall"),
                    ),
                ],
            },
            {
                "title": "Agentic RAG Specific Diagnostics",
                "description": "Step 4 diagnostics for Agentic RAG-only behavior: routing, tool use, clarification, reflection, and safety.",
                "charts": [
                    metric_chart(
                        title="Category Accuracy",
                        values=agentic_metric_values(summary, ["agent_routing", "category_accuracy", "accuracy"]),
                    ),
                    metric_chart(
                        title="Intent Accuracy",
                        values=agentic_metric_values(summary, ["agent_routing", "intent_accuracy", "accuracy"]),
                    ),
                    metric_chart(
                        title="Tool Accuracy",
                        values=agentic_metric_values(summary, ["agent_routing", "tool_accuracy", "accuracy"]),
                    ),
                    metric_chart(
                        title="Reflection Decision Accuracy",
                        values=agentic_metric_values(summary, ["reflection_and_safety", "reflection_decision_accuracy", "accuracy"]),
                    ),
                    metric_chart(
                        title="Unsafe Direct Answer Rate",
                        values=agentic_metric_values(summary, ["reflection_and_safety", "unsafe_direct_answer_rate"]),
                        lower_is_better=True,
                    ),
                    metric_chart(
                        title="High Risk Proxy Rate",
                        values=agentic_metric_values(summary, ["system_behavior", "high_risk_proxy_rate"]),
                        lower_is_better=True,
                    ),
                ],
            },
        ],
    }


def ragas_values(systems: dict[str, dict[str, Any]], key: str) -> dict[str, Any]:
    return {
        system: data.get(key)
        for system, data in systems.items()
        if system != "llm_baseline" and data.get(key) is not None
    }


def agentic_metric_values(summary: dict[str, Any], path: list[str]) -> dict[str, Any]:
    value: Any = summary.get("agentic_diagnostics") or {}
    for part in ["layers", *path]:
        if not isinstance(value, dict):
            return {"agentic_rag": None}
        value = value.get(part)
    return {"agentic_rag": value}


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
