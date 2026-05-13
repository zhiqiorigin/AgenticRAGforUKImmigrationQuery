from __future__ import annotations

import argparse
import asyncio
from datetime import datetime
from pathlib import Path

from app.evaluation.case_filters import filter_cases_by_turn_mode
from app.evaluation.common import (
    DEFAULT_CASES_PATH,
    DEFAULT_OUTPUT_DIR,
    format_metric,
    load_cases,
    run_eval,
    summarize,
    write_outputs,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run Agentic RAG evaluation only and write reusable output files."
    )
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES_PATH)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR / "agent_system")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--knowledge-base-id", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--include-multi-turn",
        action="store_true",
        help="Include multi-turn cases. By default only single-turn cases are evaluated.",
    )
    return parser.parse_args()


async def async_main() -> None:
    args = parse_args()
    cases = filter_cases_by_turn_mode(load_cases(args.cases), args.include_multi_turn)
    if args.limit:
        cases = cases[: args.limit]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = args.output_dir / timestamp

    print(f"Loaded {len(cases)} cases from {args.cases}")
    print(f"Case mode: {'single + multi-turn' if args.include_multi_turn else 'single-turn only'}")
    print("Running mode: agentic")
    print("Calling Agentic RAG directly; no Standard RAG baseline is run.")

    results = await run_eval(
        cases=cases,
        modes=["agentic"],
        top_k=args.top_k,
        knowledge_base_id=args.knowledge_base_id,
        rag_category_mode="none",
    )
    summary = summarize(results)
    write_outputs(results, summary, output_dir)

    mode_summary = summary["by_mode"]["agentic"]
    print("\nSummary")
    print(
        f"- agentic: pass_rate={mode_summary['pass_rate']}, "
        f"passed={mode_summary['passed']}/{mode_summary['cases']}, "
        f"avg_latency_ms={mode_summary['avg_latency_ms']}, "
        f"avg_citations={mode_summary['avg_citations']}, "
        f"tool_accuracy={format_metric(mode_summary['tool_selection_accuracy'])}, "
        f"wrong_fee_rate={mode_summary['wrong_fee_rate']}"
    )
    print(f"\nWrote evaluation outputs to: {output_dir}")


def main() -> None:
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
