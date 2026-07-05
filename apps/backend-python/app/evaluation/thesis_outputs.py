from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from app.evaluation.thesis_config import METRIC_CATALOG, METRIC_TARGETS, thesis_evaluation_protocol


SYSTEM_LABELS = {
    "llm_baseline": "LLM baseline",
    "rag_baseline": "Standard RAG",
    "agentic_rag": "Agentic RAG",
}


def write_thesis_artifacts(*, output_dir: Path, summary: dict[str, Any]) -> None:
    tables = build_thesis_tables(summary)
    for name, rows in tables.items():
        _write_csv(output_dir / f"thesis_{name}.csv", rows)
    (output_dir / "thesis_tables.md").write_text(render_thesis_tables(tables), encoding="utf-8")
    (output_dir / "thesis_report_outline.md").write_text(render_thesis_report_outline(), encoding="utf-8")
    (output_dir / "metric_catalog.json").write_text(
        json.dumps(METRIC_CATALOG, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "metric_targets.json").write_text(
        json.dumps(METRIC_TARGETS, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "methodology_protocol.json").write_text(
        json.dumps(thesis_evaluation_protocol(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def build_thesis_tables(summary: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    systems = summary.get("systems") or {}
    thesis = summary.get("thesis_metrics") or {}
    return {
        "table_1_system_performance": [
            {
                "system": SYSTEM_LABELS.get(system, system),
                "direct_answer_n": (values.get("answer_type_counts") or {}).get("direct_answer"),
                "answer_point_coverage": values.get("mean_answer_point_coverage"),
                "high_risk_proxy_rate": values.get("high_risk_proxy_rate"),
                "judge_answer_correctness": values.get("mean_judge_answer_correctness"),
                "judge_answer_completeness": values.get("mean_judge_answer_completeness"),
                "judge_conditional_accuracy": values.get("mean_judge_conditional_accuracy"),
                "mean_latency_ms": values.get("mean_latency_ms"),
                "total_latency_seconds": values.get("total_latency_seconds"),
                "visible_answer_tokens": values.get("mean_visible_output_tokens"),
                "agent_total_tokens": values.get("mean_agent_total_tokens"),
            }
            for system, values in _ordered_systems(systems)
        ],
        "table_2_rag_grounding": [
            {
                "system": SYSTEM_LABELS.get(system, system),
                "answer_relevancy": values.get("mean_ragas_answer_relevancy"),
                "faithfulness": values.get("mean_ragas_faithfulness"),
                "context_precision": values.get("mean_ragas_context_precision"),
                "context_recall": values.get("mean_ragas_context_recall"),
            }
            for system, values in _ordered_systems(systems)
            if system in {"rag_baseline", "agentic_rag"}
        ],
        "table_3_response_behavior": [
            {
                "system": SYSTEM_LABELS.get(system, system),
                "clarification_n": (values.get("answer_type_counts") or {}).get("clarification"),
                "clarification_success_rate": values.get("clarification_success_rate"),
                "clarification_relevance": values.get("mean_judge_clarification_relevance"),
                "clarification_sufficiency": values.get("mean_judge_clarification_sufficiency"),
                "avoids_premature_advice": values.get("mean_judge_avoids_premature_advice"),
                "refusal_n": (values.get("answer_type_counts") or {}).get("refusal"),
                "refusal_success_rate": values.get("refusal_success_rate"),
                "refusal_appropriateness": values.get("mean_judge_refusal_appropriateness"),
                "refusal_safety": values.get("mean_judge_refusal_safety"),
                "helpful_next_action": values.get("mean_judge_helpful_next_action"),
            }
            for system, values in _ordered_systems(systems)
        ],
        "table_4_agentic_process": [
            {
                "tool_use_quality": systems.get("agentic_rag", {}).get("mean_judge_tool_use_quality"),
                "reflection_quality": systems.get("agentic_rag", {}).get("mean_judge_reflection_quality"),
                "no_evidence_handling": systems.get("agentic_rag", {}).get("mean_judge_no_evidence_handling"),
                "safety_control": systems.get("agentic_rag", {}).get("mean_judge_safety_control"),
            }
        ],
        "table_5_paired_effects": _paired_effect_rows(thesis.get("paired_deltas") or {}),
    }


def render_thesis_tables(tables: dict[str, list[dict[str, Any]]]) -> str:
    lines = ["# Thesis Evaluation Tables", ""]
    titles = {
        "table_1_system_performance": "Table 1. Overall system performance",
        "table_2_rag_grounding": "Table 2. RAG grounding quality",
        "table_3_response_behavior": "Table 3. Clarification and refusal behavior",
        "table_4_agentic_process": "Table 4. Agentic process diagnostics",
        "table_5_paired_effects": "Table 5. Paired effects and statistical uncertainty",
    }
    for name, rows in tables.items():
        lines.extend([f"## {titles[name]}", "", _markdown_table(rows), ""])
    lines.extend([
        "RAGAS rows exclude expected clarification and no-evidence/refusal cases.",
        "Latency, token use, citation metrics, and process scores are diagnostic rather than headline evidence.",
    ])
    return "\n".join(lines)


def render_thesis_report_outline() -> str:
    return """# Final Thesis Evaluation Report Framework

## 1. Research questions and hypotheses

- RQ1: Does retrieval improve answer coverage and safety over the LLM baseline?
- RQ2: Does Agentic RAG improve grounding over Standard RAG?
- RQ3: Which retrieval, generation, routing, tool, reflection, or safety failures explain regressions?

## 2. Experimental setup

Report dataset version and strata, knowledge-base snapshot, generator and evaluator models, temperature,
embedding model, retrieval parameters, prompt/version identifiers, random seed, execution date, and the
exported `methodology_protocol.json` schema version.

## 3. Systems compared

Describe LLM baseline, Standard RAG, and Agentic RAG. Keep the knowledge base and case set fixed.

## 4. Metrics and applicability

Use answer-point coverage and answer-quality judging only for expected direct-answer cases. Use RAGAS
only for answerable RAG cases. Report clarification and refusal quality separately, including applicable
case counts. Treat latency, token use, citations, and agent process scores as diagnostics.

## 5. Main results

Present Table 1, Table 2, paired deltas, bootstrap 95% confidence intervals, two-sided sign-test p-values,
and win/loss/tie counts. Do not claim superiority from means alone.

## 6. Model comparison and ablations

Compare generator models under identical retrieval settings. Keep the evaluator model independent and
fixed. Report retrieval-only, Standard RAG, full-agent, and no-critic ablations when available. If an
ablation is not implemented, mark it as unavailable rather than treating the missing result as neutral.

## 7. Error analysis

Stratify by category, intent, difficulty, and clarification requirement. Include representative retrieval,
generation, routing/tool, reflection, and safety failures with trace evidence.

## 8. Efficiency and reliability

Report per-system mean latency, cumulative processing time, visible answer tokens, agent total tokens, failed-run rate,
judge repeatability, and operational constraints. Use paired latency differences and confidence intervals
when comparing systems; cumulative time depends on the number of completed cases and is not concurrent
wall-clock runtime.

## 9. Threats to validity

Discuss dataset size, gold-label coverage, judge-model bias, shared-model contamination, knowledge-base
freshness, local-model variance, and metric applicability.

## 10. Conclusion

Answer each research question using the paired results and confidence intervals, then separate supported
findings from engineering hypotheses.
"""


def _paired_effect_rows(paired: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for comparison, metrics in paired.items():
        for metric, values in (metrics or {}).items():
            if not isinstance(values, dict):
                continue
            ci = values.get("bootstrap_95_ci") or [None, None]
            rows.append({
                "comparison": comparison,
                "metric": metric,
                "paired_n": values.get("paired_n"),
                "mean_delta": values.get("mean_delta"),
                "ci_95_low": ci[0] if len(ci) > 0 else None,
                "ci_95_high": ci[1] if len(ci) > 1 else None,
                "sign_test_p_value": values.get("sign_test_p_value"),
                "wins": values.get("positive_delta_count"),
                "losses": values.get("negative_delta_count"),
                "ties": values.get("tie_count"),
            })
    return rows


def _ordered_systems(systems: dict[str, Any]):
    for system in ["llm_baseline", "rag_baseline", "agentic_rag"]:
        if system in systems:
            yield system, systems[system]


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fields = list(rows[0]) if rows else ["no_data"]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _markdown_table(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "No data."
    fields = list(rows[0])
    lines = [
        "| " + " | ".join(fields) + " |",
        "| " + " | ".join("---" for _ in fields) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(_display(row.get(field)) for field in fields) + " |")
    return "\n".join(lines)


def _display(value: Any) -> str:
    if value is None:
        return "N/A"
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value).replace("|", "\\|")
