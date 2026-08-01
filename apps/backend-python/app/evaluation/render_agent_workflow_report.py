from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from app.evaluation.agent_workflow.report import write_evaluation_artifacts
from app.evaluation.agent_workflow.scoring import (
    summarize_agent1_records,
    summarize_reflection_records,
    summarize_workflow_records,
)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Regenerate Agent workflow HTML and derived artifacts without rerunning models."
    )
    parser.add_argument("--run-dir", type=Path, required=True)
    args = parser.parse_args()
    run_dir = args.run_dir.resolve()
    if not run_dir.is_dir():
        raise FileNotFoundError(f"run directory does not exist: {run_dir}")

    summary_path = run_dir / "summary.json"
    summaries = (
        json.loads(summary_path.read_text(encoding="utf-8"))
        if summary_path.exists()
        else {}
    )
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    records_by_dataset = {
        name: records
        for name, records in (
            ("agent1", load_jsonl(run_dir / "agent1_outputs.jsonl")),
            ("reflection", load_jsonl(run_dir / "reflection_outputs.jsonl")),
            (
                "reflection_extension",
                load_jsonl(run_dir / "reflection_extension_outputs.jsonl"),
            ),
            ("workflow", load_jsonl(run_dir / "workflow_outputs.jsonl")),
        )
        if records
    }
    if not records_by_dataset:
        raise ValueError(f"no evaluation output JSONL files found in {run_dir}")

    summarizers = {
        "agent1": summarize_agent1_records,
        "reflection": summarize_reflection_records,
        "reflection_extension": summarize_reflection_records,
        "workflow": summarize_workflow_records,
    }
    # Derived metrics must be recomputed from immutable JSONL records so a
    # renamed or corrected metric cannot leave a stale summary/report behind.
    for name, records in records_by_dataset.items():
        summaries[name] = summarizers[name](records)

    write_evaluation_artifacts(
        run_dir=run_dir,
        records_by_dataset=records_by_dataset,
        summaries=summaries,
        manifest=manifest,
    )
    print(
        json.dumps(
            {
                "run_dir": str(run_dir),
                "main_report": str(run_dir / "report.html"),
                "agent1_report": str(run_dir / "workflow_agent1_report.html"),
                "agent2_report": str(run_dir / "workflow_agent2_report.html"),
                "reflection_report": str(run_dir / "workflow_agent3_report.html"),
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
