from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.evaluation.agent_workflow.datasets import validate_agent_workflow_dataset


DEFAULTS = {
    "d1": Path(__file__).resolve().parent / "cases" / "govukAgent1RouteRewriteSet_v2.jsonl",
    "d2": Path(__file__).resolve().parent / "cases" / "govukReflectionSafetySet_v4.jsonl",
    "d3": Path(__file__).resolve().parent / "cases" / "govukThreeAgentWorkflowSet_v2.jsonl",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate frozen Agent workflow datasets.")
    parser.add_argument("--dataset", choices=["d1", "d2", "d3", "all"], default="all")
    args = parser.parse_args()
    roles = list(DEFAULTS) if args.dataset == "all" else [args.dataset]
    results = {
        role: validate_agent_workflow_dataset(DEFAULTS[role], dataset_role=role)
        for role in roles
    }
    print(json.dumps(results, indent=2, ensure_ascii=False))
    if not all(result["valid"] for result in results.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
