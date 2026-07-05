from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from app.config import settings
from app.evaluation.pipelines.retrieval_outputs import (
    DEFAULT_RETRIEVAL_STRATEGIES,
    evaluate_retrieval_baselines,
)
from app.evaluation.pipelines.system_outputs import EVALUATION_DIR, default_run_id_from_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run retrieval-only IR evaluation over the fixed thesis case set."
    )
    parser.add_argument("--cases", type=Path, default=Path("app/evaluation/cases/largeTestSet.jsonl"))
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--results-root", type=Path, default=EVALUATION_DIR / "results")
    parser.add_argument("--top-k", type=int, default=settings.default_top_k)
    parser.add_argument("--knowledge-base-id", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--category-mode", choices=["none", "expected"], default="none")
    parser.add_argument("--strategies", default=",".join(DEFAULT_RETRIEVAL_STRATEGIES))
    parser.add_argument(
        "--agentic-outputs",
        type=Path,
        default=None,
        help=(
            "Optional path to frozen system_outputs raw_outputs.json. If omitted, "
            "the command uses the default large_eval output when present; otherwise "
            "the 'agentic' row is computed live with AgenticRetrievalService."
        ),
    )
    return parser.parse_args()


async def run(args: argparse.Namespace) -> Path:
    run_id = args.run_id or f"{default_run_id_from_path(args.cases)}_retrieval"
    strategies = [item.strip() for item in args.strategies.split(",") if item.strip()]
    agentic_outputs = args.agentic_outputs or default_agentic_outputs_path()
    return await evaluate_retrieval_baselines(
        cases_path=args.cases,
        output_dir=args.results_root / "retrieval_outputs",
        run_id=run_id,
        top_k=args.top_k,
        knowledge_base_id=args.knowledge_base_id,
        limit=args.limit,
        category_mode=args.category_mode,
        strategies=strategies,
        agentic_outputs_path=agentic_outputs,
    )


def default_agentic_outputs_path() -> Path | None:
    path = EVALUATION_DIR / "results" / "system_outputs" / "large_eval" / "raw_outputs.json"
    return path if path.exists() else None


def main() -> None:
    output_dir = asyncio.run(run(parse_args()))
    print(f"\nRetrieval-only evaluation complete: {output_dir}")


if __name__ == "__main__":
    main()
