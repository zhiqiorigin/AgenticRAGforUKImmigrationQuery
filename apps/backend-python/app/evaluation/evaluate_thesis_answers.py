from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from app.core.llm.service import LLMService
from app.evaluation.model_runtime import model_settings
from app.evaluation.pipelines.judge_outputs import (
    JUDGE_TASK_AGENTIC_PROCESS,
    JUDGE_TASK_CLARIFICATION,
    JUDGE_TASK_DIRECT_ANSWER,
    JUDGE_TASK_REFUSAL,
    judge_existing_outputs,
)
from app.evaluation.pipelines.ragas_outputs import run_ragas_scores
from app.evaluation.pipelines.report_outputs import build_evaluation_report
from app.evaluation.pipelines.score_outputs import score_existing_outputs
from app.evaluation.pipelines.system_outputs import EVALUATION_DIR, default_run_id_from_path, resolve_run_id
from app.evaluation.run_artifacts import reset_run_targets


THESIS_RAGAS_METRICS = [
    "context_precision",
    "context_recall",
    "faithfulness",
    "answer_relevancy",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Phase 2: evaluate frozen system answers and build the thesis report."
    )
    parser.add_argument("--system-outputs", type=Path, required=True)
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--results-root", type=Path, default=EVALUATION_DIR / "results")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--evaluator-provider", default=None)
    parser.add_argument("--evaluator-model", default=None)
    parser.add_argument("--judge-repeats", type=int, default=3)
    parser.add_argument("--skip-ragas", action="store_true")
    parser.add_argument("--skip-judge", action="store_true")
    parser.add_argument("--dry-run-external", action="store_true")
    return parser.parse_args()


async def evaluate_thesis_answers(args: argparse.Namespace) -> Path:
    run_id = resolve_run_id(args.run_id or default_run_id_from_path(args.system_outputs))
    validate_judge_repeats(
        judge_repeats=args.judge_repeats,
        skip_judge=args.skip_judge,
    )
    report_dir = args.results_root / "reports" / run_id
    reset_run_targets([report_dir])
    report_dir.mkdir(parents=True, exist_ok=False)
    artifacts_root = report_dir / "artifacts"

    score_dir = score_existing_outputs(
        input_dir=args.system_outputs,
        output_dir=artifacts_root / "scored_outputs",
        run_id=run_id,
        seed=args.seed,
    )

    ragas_dir = None
    judge_dirs: list[Path] = []
    with model_settings(args.evaluator_provider, args.evaluator_model):
        if not args.skip_ragas:
            ragas_dir = run_ragas_scores(
                input_dir=score_dir,
                output_dir=artifacts_root / "ragas_outputs",
                run_id=run_id,
                metrics=THESIS_RAGAS_METRICS,
                dry_run=args.dry_run_external,
            )
        if not args.skip_judge:
            judge_service = None if args.dry_run_external else LLMService()
            judge_root = artifacts_root / "judge_outputs"
            answer_type_dirs = []
            for suffix, judge_task in [
                ("direct", JUDGE_TASK_DIRECT_ANSWER),
                ("clarification", JUDGE_TASK_CLARIFICATION),
                ("refusal", JUDGE_TASK_REFUSAL),
            ]:
                answer_type_dirs.append(
                    await judge_existing_outputs(
                        input_dir=score_dir,
                        output_dir=judge_root,
                        run_id=f"{run_id}_{suffix}",
                        seed=args.seed,
                        dry_run=args.dry_run_external,
                        judge_task=judge_task,
                        judge_repeats=args.judge_repeats,
                        llm_service=judge_service,
                    )
                )
            agentic_dir = await judge_existing_outputs(
                input_dir=score_dir,
                output_dir=judge_root,
                run_id=f"{run_id}_agentic",
                seed=args.seed,
                dry_run=args.dry_run_external,
                judge_task=JUDGE_TASK_AGENTIC_PROCESS,
                judge_repeats=args.judge_repeats,
                llm_service=judge_service,
            )
            judge_dirs = [*answer_type_dirs, agentic_dir]

    return build_evaluation_report(
        scored_dir=score_dir,
        judge_dir=judge_dirs or None,
        ragas_dir=ragas_dir,
        output_dir=args.results_root / "reports",
        run_id=run_id,
        prepare_output_dir=False,
    )


def validate_judge_repeats(*, judge_repeats: int, skip_judge: bool) -> None:
    if skip_judge:
        return
    if judge_repeats < 1:
        raise ValueError("--judge-repeats must be at least 1 when judge evaluation is enabled.")


def main() -> None:
    report_dir = asyncio.run(evaluate_thesis_answers(parse_args()))
    print(f"\nPhase 2 complete. Thesis evaluation report: {report_dir}")


if __name__ == "__main__":
    main()
