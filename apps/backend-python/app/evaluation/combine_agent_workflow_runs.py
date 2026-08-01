from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.evaluation.agent_workflow.report import write_evaluation_artifacts
from app.evaluation.agent_workflow.scoring import (
    summarize_agent1_records,
    summarize_reflection_records,
    summarize_workflow_records,
)
from app.evaluation.core.artifacts import prepare_run_directory


DATASETS = ("agent1", "reflection", "workflow")
SUMMARY_BUILDERS = {
    "agent1": summarize_agent1_records,
    "reflection": summarize_reflection_records,
    "workflow": summarize_workflow_records,
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Combine completed Agent workflow runs without re-running models."
    )
    parser.add_argument("--agent1-run", type=Path, required=True)
    parser.add_argument("--reflection-run", type=Path, required=True)
    parser.add_argument("--workflow-run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    inputs = {
        "agent1": args.agent1_run,
        "reflection": args.reflection_run,
        "workflow": args.workflow_run,
    }
    records: dict[str, list[dict]] = {}
    summaries: dict[str, dict] = {}
    source_manifests: dict[str, dict] = {}
    for dataset in DATASETS:
        run_dir = inputs[dataset]
        records[dataset] = load_jsonl(run_dir / f"{dataset}_outputs.jsonl")
        summaries[dataset] = SUMMARY_BUILDERS[dataset](records[dataset])
        source_manifests[dataset] = json.loads(
            (run_dir / "manifest.json").read_text(encoding="utf-8")
        )
    output = prepare_run_directory(args.output)
    write_evaluation_artifacts(
        run_dir=output,
        records_by_dataset=records,
        summaries=summaries,
        manifest={
            "schema_version": "agent-workflow-evaluation-combined-v1",
            "source_runs": {key: str(value) for key, value in inputs.items()},
            "source_manifests": source_manifests,
        },
    )
    print(json.dumps({"run_dir": str(output), "summaries": summaries}, indent=2))


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


if __name__ == "__main__":
    main()
