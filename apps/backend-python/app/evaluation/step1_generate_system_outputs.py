from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from app.config import settings
from app.evaluation.pipelines.system_outputs import (
    DEFAULT_CASES_PATH,
    DEFAULT_GENERATION_OUTPUT_DIR,
    SYSTEMS,
    default_run_id_from_path,
    generate_and_write_outputs,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Step 1: run LLM/RAG/Agentic systems and store raw answers.")
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES_PATH)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_GENERATION_OUTPUT_DIR)
    parser.add_argument(
        "--run-id",
        default=None,
        help="Output subdirectory name. Defaults to the cases filename. Use 'timestamp' to keep a historical run.",
    )
    parser.add_argument(
        "--output-name",
        default=None,
        help="Alias for --run-id. Use this to name the output folder, for example 'short_15'.",
    )
    parser.add_argument("--systems", default=",".join(SYSTEMS), help="Comma-separated system names.")
    parser.add_argument("--top-k", type=int, default=settings.default_top_k)
    parser.add_argument("--knowledge-base-id", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--rag-category-mode",
        choices=["none", "expected"],
        default="none",
        help="Use expected category for RAG only when measuring an oracle-filtered upper bound.",
    )
    parser.add_argument(
        "--agent-category-mode",
        choices=["none", "expected"],
        default="none",
        help="Use expected category for Agentic RAG only when measuring an oracle-routed upper bound.",
    )
    return parser.parse_args()


async def async_main() -> None:
    args = parse_args()
    systems = [item.strip() for item in args.systems.split(",") if item.strip()]
    run_dir = await generate_and_write_outputs(
        cases_path=args.cases,
        output_dir=args.output_dir,
        run_id=args.output_name or args.run_id or default_run_id_from_path(args.cases),
        systems=systems,
        top_k=args.top_k,
        knowledge_base_id=args.knowledge_base_id,
        limit=args.limit,
        rag_category_mode=args.rag_category_mode,
        agent_category_mode=args.agent_category_mode,
    )
    print(f"\nWrote system outputs to: {run_dir}")


def main() -> None:
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
