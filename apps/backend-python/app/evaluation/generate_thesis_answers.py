from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from app.config import settings
from app.evaluation.model_runtime import model_settings
from app.evaluation.pipelines.system_outputs import (
    EVALUATION_DIR,
    SYSTEMS,
    default_run_id_from_path,
    generate_and_write_outputs,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Phase 1: generate and freeze LLM, RAG, and Agentic RAG answers."
    )
    parser.add_argument("--cases", type=Path, default=Path("app/evaluation/cases/agentic_rag_final_short_15.jsonl"))
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--results-root", type=Path, default=EVALUATION_DIR / "results")
    parser.add_argument("--systems", default=",".join(SYSTEMS))
    parser.add_argument("--top-k", type=int, default=settings.default_top_k)
    parser.add_argument("--knowledge-base-id", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--generator-provider", default=None)
    parser.add_argument("--generator-model", default=None)
    return parser.parse_args()


async def generate_thesis_answers(args: argparse.Namespace) -> Path:
    run_id = args.run_id or default_run_id_from_path(args.cases)
    systems = [item.strip() for item in args.systems.split(",") if item.strip()]
    with model_settings(args.generator_provider, args.generator_model):
        return await generate_and_write_outputs(
            cases_path=args.cases,
            output_dir=args.results_root / "system_outputs",
            run_id=run_id,
            systems=systems,
            top_k=args.top_k,
            knowledge_base_id=args.knowledge_base_id,
            limit=args.limit,
            rag_category_mode="none",
            agent_category_mode="none",
        )


def main() -> None:
    output_dir = asyncio.run(generate_thesis_answers(parse_args()))
    print(f"\nPhase 1 complete. Frozen system answers: {output_dir}")


if __name__ == "__main__":
    main()
