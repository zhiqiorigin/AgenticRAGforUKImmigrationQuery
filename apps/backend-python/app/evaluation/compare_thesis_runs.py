from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare completed thesis evaluation runs/models.")
    parser.add_argument("report_dirs", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, default=Path("app/evaluation/results/model_comparison.csv"))
    return parser.parse_args()


def build_model_comparison(report_dirs: list[Path], output: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for report_dir in report_dirs:
        summary = json.loads((report_dir / "evaluation_summary.json").read_text(encoding="utf-8"))
        provenance = summary.get("run_provenance") or {}
        evaluator = summary.get("evaluation_provenance") or {}
        for system, metrics in (summary.get("systems") or {}).items():
            rows.append({
                "run_id": report_dir.name,
                "generator_provider": provenance.get("generator_provider"),
                "generator_model": provenance.get("generator_model"),
                "embedding_model": provenance.get("embedding_model"),
                "judge_models": " | ".join(evaluator.get("judge_models") or []),
                "ragas_llm_model": evaluator.get("ragas_llm_model"),
                "system": system,
                "answer_point_coverage": metrics.get("mean_answer_point_coverage"),
                "response_type_accuracy": metrics.get("response_type_accuracy"),
                "high_risk_proxy_rate": metrics.get("high_risk_proxy_rate"),
                "ragas_answer_relevancy": metrics.get("mean_ragas_answer_relevancy"),
                "ragas_faithfulness": metrics.get("mean_ragas_faithfulness"),
                "ragas_context_precision": metrics.get("mean_ragas_context_precision"),
                "ragas_context_recall": metrics.get("mean_ragas_context_recall"),
                "latency_ms": metrics.get("mean_latency_ms"),
                "output_tokens": metrics.get("mean_output_tokens"),
            })
    output.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0]) if rows else ["run_id"]
    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main() -> None:
    args = parse_args()
    rows = build_model_comparison(args.report_dirs, args.output)
    print(f"Wrote {len(rows)} comparison rows to: {args.output}")


if __name__ == "__main__":
    main()
