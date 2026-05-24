from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from app.evaluation.score_outputs_pipeline import *
from app.evaluation.score_outputs_pipeline import score_existing_outputs
from app.evaluation.system_outputs_pipeline import *
from app.evaluation.system_outputs_pipeline import (
    DEFAULT_CASES_PATH,
    DEFAULT_GENERATION_OUTPUT_DIR,
    SYSTEMS,
    generate_and_write_outputs,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run systems and then score their outputs. Prefer run_system_outputs.py + score_outputs.py for repeated work."
    )
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES_PATH)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_GENERATION_OUTPUT_DIR)
    parser.add_argument("--systems", default=",".join(SYSTEMS), help="Comma-separated system names.")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--knowledge-base-id", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument(
        "--rag-category-mode",
        choices=["none", "expected"],
        default="none",
        help="Use expected category for RAG only when measuring an oracle-filtered upper bound.",
    )
    return parser.parse_args()


async def async_main() -> None:
    args = parse_args()
    systems = [item.strip() for item in args.systems.split(",") if item.strip()]
    invalid = [system for system in systems if system not in SYSTEMS]
    if invalid:
        raise ValueError(f"Unsupported systems: {invalid}")

    generation_dir = await generate_and_write_outputs(
        cases_path=args.cases,
        output_dir=args.output_dir,
        systems=systems,
        top_k=args.top_k,
        knowledge_base_id=args.knowledge_base_id,
        limit=args.limit,
        rag_category_mode=args.rag_category_mode,
    )
    score_dir = score_existing_outputs(
        input_dir=generation_dir,
        output_dir=DEFAULT_EVALUATION_OUTPUT_DIR,
        seed=args.seed,
    )
    print(f"\nWrote system outputs to: {generation_dir}")
    print(f"Wrote scored outputs to: {score_dir}")


def main() -> None:
    asyncio.run(async_main())
