from __future__ import annotations

import argparse
import asyncio
from datetime import UTC, datetime
import json
from pathlib import Path

from app.core.agent_v2.agents import QueryPlanningAgent, SafetyReflectionAgent
from app.core.agent_v2.service import AgentV2Service
from app.core.llm.service import get_llm_service
from app.database import SessionLocal
from app.evaluation.agent_workflow.datasets import (
    load_agent_workflow_cases,
    validate_agent_workflow_dataset,
)
from app.evaluation.agent_workflow.report import write_evaluation_artifacts
from app.evaluation.agent_workflow.runners import (
    LiveRetrievalComparator,
    run_agent1_cases,
    run_reflection_cases,
    run_workflow_cases,
)
from app.evaluation.agent_workflow.scoring import (
    summarize_agent1_records,
    summarize_reflection_records,
    summarize_workflow_records,
)
from app.evaluation.core.artifacts import prepare_run_directory, sha256_file
from app.evaluation.core.model_runtime import model_settings
from app.evaluation.core.systems import resolve_run_id, runtime_provenance


EVALUATION_ROOT = Path(__file__).resolve().parent
CASES = {
    "d1": EVALUATION_ROOT / "cases" / "govukAgent1RouteRewriteSet_v2.jsonl",
    "d2": EVALUATION_ROOT / "cases" / "govukReflectionSafetySet_v4.jsonl",
    "d3": EVALUATION_ROOT / "cases" / "govukThreeAgentWorkflowSet_v2.jsonl",
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run formal isolated Agent evaluation or optional workflow diagnostics."
    )
    parser.add_argument("--dataset", choices=["agent1", "reflection", "workflow", "all"], default="all")
    parser.add_argument("--split", choices=["dev", "test"], default="test")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--run-id", default="timestamp")
    parser.add_argument("--provider")
    parser.add_argument("--model")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--knowledge-base-id")
    parser.add_argument("--skip-retrieval-comparison", action="store_true")
    parser.add_argument("--output-root", type=Path, default=EVALUATION_ROOT / "results" / "agent_workflow")
    args = parser.parse_args()
    asyncio.run(run(args))


async def run(args: argparse.Namespace) -> Path:
    selected = {
        "agent1": ["d1"],
        "reflection": ["d2"],
        "workflow": ["d3"],
        # Formal thesis 5.4 contains only the two isolated Agent evaluations.
        # D3 remains available explicitly as an internal integration diagnostic.
        "all": ["d1", "d2"],
    }[args.dataset]
    validations = {role: validate_agent_workflow_dataset(CASES[role], dataset_role=role) for role in selected}
    if not all(result["valid"] for result in validations.values()):
        raise ValueError(f"dataset validation failed: {validations}")
    run_id = resolve_run_id(args.run_id)
    run_dir = prepare_run_directory(args.output_root / run_id)
    records: dict[str, list[dict]] = {}
    summaries: dict[str, dict] = {}
    db = None
    with model_settings(args.provider, args.model):
        llm = get_llm_service()
        try:
            if "d1" in selected:
                d1_cases = load_agent_workflow_cases(
                    CASES["d1"], dataset_role="d1", split=args.split, limit=args.limit
                )
                comparator = None
                if not args.skip_retrieval_comparison:
                    db = db or SessionLocal()
                    comparator = LiveRetrievalComparator(
                        db=db,
                        top_k=args.top_k,
                        knowledge_base_id=args.knowledge_base_id,
                    )
                records["agent1"] = await run_agent1_cases(
                    d1_cases,
                    agent=QueryPlanningAgent(llm_service=llm),
                    retrieval_comparator=comparator,
                )
                summaries["agent1"] = summarize_agent1_records(records["agent1"])
            if "d2" in selected:
                d2_cases = load_agent_workflow_cases(
                    CASES["d2"], dataset_role="d2", split=args.split, limit=args.limit
                )
                records["reflection"] = await run_reflection_cases(
                    d2_cases,
                    agent=SafetyReflectionAgent(llm_service=llm),
                )
                summaries["reflection"] = summarize_reflection_records(records["reflection"])
                extension_records = [
                    record
                    for record in records["reflection"]
                    if record.get("cohort") == "v4_extension"
                ]
                if extension_records:
                    records["reflection_extension"] = extension_records
                    summaries["reflection_extension"] = summarize_reflection_records(
                        extension_records
                    )
            if "d3" in selected:
                d3_cases = load_agent_workflow_cases(
                    CASES["d3"], dataset_role="d3", split="test", limit=args.limit
                )
                db = db or SessionLocal()
                records["workflow"] = await run_workflow_cases(
                    d3_cases,
                    service=AgentV2Service(),
                    db=db,
                    top_k=args.top_k,
                    knowledge_base_id=args.knowledge_base_id,
                )
                summaries["workflow"] = summarize_workflow_records(records["workflow"])
        finally:
            if db is not None:
                db.close()
    manifest = {
        "schema_version": "agent-workflow-evaluation-v2",
        "generated_at": datetime.now(UTC).isoformat(),
        "run_id": run_id,
        "dataset": args.dataset,
        "split": args.split,
        "limit": args.limit,
        "top_k": args.top_k,
        "skip_retrieval_comparison": args.skip_retrieval_comparison,
        "provenance": runtime_provenance(),
        "datasets": {
            role: {"path": str(CASES[role]), "sha256": sha256_file(CASES[role]), **validations[role]}
            for role in selected
        },
    }
    write_evaluation_artifacts(
        run_dir=run_dir,
        records_by_dataset=records,
        summaries=summaries,
        manifest=manifest,
    )
    print(json.dumps({"run_dir": str(run_dir), "summaries": summaries}, indent=2, ensure_ascii=False))
    return run_dir


if __name__ == "__main__":
    main()
