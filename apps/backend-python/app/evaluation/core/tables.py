from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from app.evaluation.core.schemas import RAG_SYSTEMS, SYSTEMS, SYSTEM_AGENTIC_RAG


SYSTEM_LABELS = {
    "llm_baseline": "LLM-only",
    "rag_baseline": "Dense Vector RAG (basic prompt)",
    "hybrid_rerank_rag": "Hybrid RAG + Rerank (basic prompt)",
    "agentic_rag": "Agentic RAG",
    "bm25_retrieval": "BM25",
    "dense_vector_retrieval": "Dense Vector",
    "hybrid_candidates_retrieval": "Hybrid Candidates",
    "hybrid_rerank_retrieval": "Hybrid Rerank",
}

def build_chapter5_tables(summary: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    return {
        "table_5_1_metric_map": metric_map_rows(),
        "table_5_2a_retrieval_only": system_rows(
            summary.get("retrieval_only") or {},
            ["bm25_retrieval", "dense_vector_retrieval", "hybrid_candidates_retrieval", "hybrid_rerank_retrieval"],
            [
                "precision_at_3",
                "precision_at_5",
                "recall_at_3",
                "recall_at_5",
                "mrr",
                "ndcg_at_3",
                "ndcg_at_5",
                "hit_rate_at_3",
                "hit_rate_at_5",
            ],
        ),
        "table_5_2b_fee_accuracy": system_rows(
            summary.get("fee_accuracy") or {},
            SYSTEMS,
            ["fee_exact_match_rate", "fee_fact_recall", "unsupported_answer_rate"],
        ),
        "table_5_3_ragas_grounding": system_rows(
            summary.get("ragas_grounding") or {},
            RAG_SYSTEMS,
            ["context_precision", "context_recall", "faithfulness", "answer_relevancy"],
        ),
        "table_5_4_response_control": system_rows(
            summary.get("response_control") or {},
            SYSTEMS,
            ["response_control_accuracy", "unsupported_answer_rate", "false_refusal_rate"],
        ),
        "table_5_5_agentic_workflow": system_rows(
            summary.get("agentic_workflow") or {},
            [SYSTEM_AGENTIC_RAG],
            [
                "workflow_decision_accuracy",
                "tool_selection_accuracy",
                "reflection_decision_accuracy",
                "next_action_accuracy",
                "evidence_status_accuracy",
                "false_approve_rate",
                "retry_rate",
                "revision_rate",
                "mean_step_count",
            ],
        ),
        "table_5_6_robustness": system_rows(
            summary.get("robustness") or {},
            SYSTEMS,
            ["pair_count", "answer_retention", "robust_failure_rate", "risk_delta"],
        ),
        "table_5_7_efficiency": system_rows(
            summary.get("efficiency") or {},
            SYSTEMS,
            [
                "mean_latency_ms",
                "p95_latency_ms",
                "mean_llm_calls",
                "mean_retrieval_calls",
                "mean_input_tokens",
                "mean_output_tokens",
                "mean_total_tokens",
            ],
        ),
    }


def metric_map_rows() -> list[dict[str, Any]]:
    return [
        {"section": "5.2a", "rq": "RQ1", "dimension": "Retrieval-only source recall and ranking"},
        {"section": "5.2b", "rq": "RQ1", "dimension": "Fee answer accuracy"},
        {"section": "5.3", "rq": "RQ2", "dimension": "RAGAS grounding"},
        {"section": "5.4", "rq": "RQ3", "dimension": "Response control and safety"},
        {"section": "5.5", "rq": "RQ3/RQ5", "dimension": "Agentic workflow diagnosis"},
        {"section": "5.6", "rq": "RQ4", "dimension": "Robustness"},
        {"section": "5.7", "rq": "RQ5", "dimension": "Efficiency and cost"},
    ]


def system_rows(summary_block: dict[str, Any], systems: list[str], fields: list[str]) -> list[dict[str, Any]]:
    rows = []
    for system in systems:
        values = dict(summary_block.get(system) or {})
        rows.append({"system": SYSTEM_LABELS.get(system, system), **{field: values.get(field) for field in fields}})
    return rows


def write_tables(*, output_dir: Path, tables: dict[str, list[dict[str, Any]]]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        write_csv(output_dir / f"{name}.csv", rows)
    (output_dir / "chapter5_tables.md").write_text(render_markdown_tables(tables), encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fields = list(rows[0]) if rows else ["no_data"]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def render_markdown_tables(tables: dict[str, list[dict[str, Any]]]) -> str:
    lines = ["# Chapter 5 Evaluation Tables", ""]
    for name, rows in tables.items():
        lines.extend([f"## {name}", "", markdown_table(rows), ""])
    return "\n".join(lines)


def markdown_table(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "No rows."
    fields = list(rows[0])
    lines = [
        "| " + " | ".join(fields) + " |",
        "| " + " | ".join("---" for _ in fields) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(display(row.get(field)) for field in fields) + " |")
    return "\n".join(lines)


def display(value: Any) -> str:
    if value is None:
        return "N/A"
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value).replace("|", "\\|")
