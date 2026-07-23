from __future__ import annotations

import argparse
import asyncio
import csv
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.config import settings
from app.core.llm.service import LLMService
from app.evaluation.core.aggregation import (
    build_chapter5_summary,
    summarize_objective_accuracy,
    summarize_objective_accuracy_by_category,
)
from app.evaluation.core.datasets import (
    DATASET_E1,
    DATASET_OBJECTIVE,
    validate_dataset,
    write_validation_outputs,
)
from app.evaluation.core.html_report import render_html_report
from app.evaluation.core.outputs import write_frozen_outputs
from app.evaluation.core.scoring import (
    build_ragas_dataset_rows,
    load_dataset_json,
    load_frozen_outputs,
    score_outputs,
)
from app.evaluation.core.tables import build_chapter5_tables, write_tables
from app.evaluation.core.model_runtime import model_settings
from app.evaluation.core.judges import (
    JUDGE_TASK_AGENTIC_PROCESS,
    JUDGE_TASK_CITATION_SUPPORT,
    JUDGE_TASK_CLARIFICATION,
    JUDGE_TASK_DIRECT_ANSWER,
    JUDGE_TASK_REFUSAL,
    judge_existing_outputs,
)
from app.evaluation.core.ragas import run_ragas_scores
from app.evaluation.core.retrieval_eval import run_retrieval_evaluation
from app.evaluation.core.systems import (
    EVALUATION_DIR,
    SYSTEMS,
    generate_system_outputs,
    load_cases,
    resolve_run_id,
)
from app.evaluation.core.artifacts import prepare_run_directory


THESIS_RAGAS_METRICS = ["context_precision", "context_recall", "faithfulness", "answer_relevancy"]
CHAPTER5_ROOT = EVALUATION_DIR / "results" / "chapter5"
# The thesis E1 run uses the complete, v3-normalised evidence dataset.  The
# 60-case file remains useful for quick smoke tests only and must be selected
# explicitly with --e1-cases/--cases.
DEFAULT_E1_CASES = EVALUATION_DIR / "cases" / "govukEvidenceTestSet250_v3.jsonl"
DEFAULT_OBJECTIVE_CASES = EVALUATION_DIR / "cases" / "govukObjectiveAnswerAccuracySet_v2.jsonl"
DEFAULT_E2_CASES = EVALUATION_DIR / "cases" / "govukScenarioControlSet.jsonl"


def validate_judge_repeats(*, judge_repeats: int, skip_judge: bool) -> None:
    if skip_judge:
        return
    if judge_repeats < 1:
        raise ValueError("judge_repeats must be at least 1")


def validate_datasets_main() -> None:
    parser = argparse.ArgumentParser(description="Validate Chapter 5 evaluation datasets.")
    parser.add_argument("--cases", type=Path, default=DEFAULT_E1_CASES)
    parser.add_argument("--dataset-role", choices=["e1", "objective", "e2"], default=DATASET_E1)
    parser.add_argument("--base-cases", type=Path, default=None)
    parser.add_argument("--run-id", default="dataset_audit")
    parser.add_argument("--output-root", type=Path, default=CHAPTER5_ROOT)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--fail-on-warning", action="store_true")
    args = parser.parse_args()

    result = validate_dataset(
        cases_path=args.cases,
        dataset_role=args.dataset_role,
        base_cases_path=args.base_cases,
        limit=args.limit,
    )
    output_dir = args.output_root / resolve_run_id(args.run_id) / "dataset_validation" / args.dataset_role
    write_validation_outputs(result=result, output_dir=output_dir)
    print(json.dumps(validation_console_summary(result, output_dir=output_dir), indent=2, ensure_ascii=False))
    if result["error_count"] or (args.fail_on_warning and result["warning_count"]):
        raise SystemExit(1)


def run_systems_main() -> None:
    output_dir = asyncio.run(run_chapter5_systems(parse_run_systems_args()))
    print(f"Chapter 5 frozen outputs: {output_dir}")


def score_outputs_main() -> None:
    parser = argparse.ArgumentParser(description="Score Chapter 5 frozen system outputs.")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--dataset-role", choices=["e1", "objective", "e2"], default="e1")
    parser.add_argument("--system-outputs", type=Path, default=None)
    parser.add_argument("--output-root", type=Path, default=CHAPTER5_ROOT)
    args = parser.parse_args()

    run_id = resolve_run_id(args.run_id)
    system_outputs = args.system_outputs or args.output_root / run_id / "system_outputs" / args.dataset_role
    output_dir = args.output_root / run_id / "scored_outputs" / args.dataset_role
    prepare_run_directory(output_dir)
    cases = load_dataset_json(system_outputs / "dataset.json")
    records = load_frozen_outputs(system_outputs / "frozen_outputs.json")
    scored = score_outputs(cases=cases, records=records)
    write_scored_outputs(
        output_dir=output_dir,
        run_id=run_id,
        dataset_role=args.dataset_role,
        system_outputs=system_outputs,
        cases=cases,
        scored=scored,
    )
    if args.dataset_role == DATASET_OBJECTIVE:
        write_objective_accuracy_summary(output_dir=output_dir, scored=scored)
    print(f"Chapter 5 scored outputs: {output_dir}")


def run_ragas_main() -> None:
    parser = argparse.ArgumentParser(description="Run RAGAS for Chapter 5 E1 scored outputs.")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--dataset-role", choices=["e1"], default="e1")
    parser.add_argument("--output-root", type=Path, default=CHAPTER5_ROOT)
    parser.add_argument("--evaluator-provider", default=None)
    parser.add_argument("--evaluator-model", default=None)
    parser.add_argument("--timeout-seconds", type=int, default=180)
    parser.add_argument("--max-workers", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    run_id = resolve_run_id(args.run_id)
    scored_dir = args.output_root / run_id / "scored_outputs" / args.dataset_role
    with model_settings(args.evaluator_provider, args.evaluator_model):
        ragas_dir = run_ragas_scores(
            input_dir=scored_dir,
            output_dir=args.output_root / run_id / "ragas",
            run_id=args.dataset_role,
            metrics=THESIS_RAGAS_METRICS,
            dry_run=args.dry_run,
            timeout_seconds=args.timeout_seconds,
            max_workers=args.max_workers,
            batch_size=args.batch_size,
        )
    print(f"Chapter 5 RAGAS outputs: {ragas_dir}")


def run_retrieval_main() -> None:
    output_dir = asyncio.run(run_chapter5_retrieval(parse_run_retrieval_args()))
    print(f"Chapter 5 retrieval evaluation: {output_dir}")


def run_judges_main() -> None:
    paths = asyncio.run(run_judges(parse_run_judges_args()))
    for path in paths:
        print(f"Chapter 5 judge outputs: {path}")


def build_report_main() -> None:
    parser = argparse.ArgumentParser(description="Build final Chapter 5 evaluation report.")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--output-root", type=Path, default=CHAPTER5_ROOT)
    parser.add_argument("--ragas-scores", type=Path, default=None)
    parser.add_argument("--judge-dir", type=Path, action="append", default=None)
    args = parser.parse_args()

    report_dir = build_chapter5_report(
        run_id=resolve_run_id(args.run_id),
        output_root=args.output_root,
        ragas_scores_path=args.ragas_scores,
        judge_dirs=args.judge_dir,
    )
    print(f"Chapter 5 report: {report_dir}")
    print(f"HTML: {report_dir / 'report.html'}")


def run_full_chapter5_main() -> None:
    output_dir = asyncio.run(run_full_chapter5(parse_full_chapter5_args()))
    print(f"Chapter 5 report: {output_dir}")
    print(f"HTML: {output_dir / 'report.html'}")


def run_agentic_chapter5_main() -> None:
    args = parse_full_chapter5_args(
        default_run_id="agentic_ch5",
        default_systems="agentic_rag",
        description="Run the Chapter 5 evaluation pipeline for Agentic RAG only.",
    )
    args.systems = "agentic_rag"
    output_dir = asyncio.run(run_full_chapter5(args))
    print(f"Agentic RAG Chapter 5 report: {output_dir}")
    print(f"HTML: {output_dir / 'report.html'}")


def validation_console_summary(result: dict[str, Any], *, output_dir: Path) -> dict[str, Any]:
    return {
        "dataset_role": result["dataset_role"],
        "case_count": result["case_count"],
        "error_count": result["error_count"],
        "warning_count": result["warning_count"],
        "govuk_source_url_ok": f"{result['govuk_source_url_ok']}/{result['govuk_source_total']}",
        "supporting_snippet_ok": f"{result['supporting_snippet_ok']}/{result['govuk_source_total']}",
        "evidence_first_claimed": f"{result['evidence_first_claimed_count']}/{result['case_count']}",
        "output_dir": str(output_dir),
    }


def parse_run_systems_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run four Chapter 5 systems and freeze normalized outputs.")
    parser.add_argument("--cases", type=Path, default=DEFAULT_E1_CASES)
    parser.add_argument("--dataset-role", choices=["e1", "objective", "e2"], default="e1")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--output-root", type=Path, default=CHAPTER5_ROOT)
    parser.add_argument("--systems", default=",".join(SYSTEMS))
    parser.add_argument("--top-k", type=int, default=settings.default_top_k)
    parser.add_argument("--knowledge-base-id", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--rag-category-mode", choices=["none", "expected"], default="none")
    parser.add_argument("--agent-category-mode", choices=["none", "expected"], default="none")
    parser.add_argument("--generator-provider", default=None)
    parser.add_argument("--generator-model", default=None)
    return parser.parse_args()


async def run_chapter5_systems(args: argparse.Namespace) -> Path:
    run_id = resolve_run_id(args.run_id)
    cases = load_cases(args.cases, limit=args.limit)
    systems = [item.strip() for item in args.systems.split(",") if item.strip()]
    with model_settings(args.generator_provider, args.generator_model):
        records = await generate_system_outputs(
            cases=cases,
            systems=systems,
            top_k=args.top_k,
            knowledge_base_id=args.knowledge_base_id,
            rag_category_mode=args.rag_category_mode,
            agent_category_mode=args.agent_category_mode,
        )
        # Freeze provenance before the temporary model override is restored.
        # Per-record model fields were already correct, but writing config after
        # this context made cross-model runs falsely claim the default model.
        output_dir = args.output_root / run_id / "system_outputs" / args.dataset_role
        write_frozen_outputs(
            output_dir=output_dir,
            records=records,
            dataset=[case.to_json() for case in cases],
            config={
                "run_id": run_id,
                "dataset_role": args.dataset_role,
                "cases_path": str(args.cases),
                "top_k": args.top_k,
                "knowledge_base_id": args.knowledge_base_id,
                "rag_category_mode": args.rag_category_mode,
                "agent_category_mode": args.agent_category_mode,
            },
        )
    return output_dir


def write_scored_outputs(
    *,
    output_dir: Path,
    run_id: str,
    dataset_role: str,
    system_outputs: Path,
    cases: list[Any],
    scored: list[dict[str, Any]],
) -> None:
    (output_dir / "config.json").write_text(
        json.dumps(
            {
                "generated_at": datetime.now(UTC).isoformat(),
                "stage": "chapter5_scoring",
                "run_id": run_id,
                "dataset_role": dataset_role,
                "system_outputs": str(system_outputs),
                "case_count": len(cases),
                "record_count": len(scored),
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (output_dir / "scored_outputs.json").write_text(json.dumps(scored, indent=2, ensure_ascii=False), encoding="utf-8")
    with (output_dir / "ragas_dataset.jsonl").open("w", encoding="utf-8") as file:
        for row in build_ragas_dataset_rows(cases=cases, records=scored):
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_objective_accuracy_summary(*, output_dir: Path, scored: list[dict[str, Any]]) -> None:
    summary = summarize_objective_accuracy(scored)
    category_rows = summarize_objective_accuracy_by_category(scored)
    (output_dir / "objective_accuracy_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    rows = [
        {
            "system": system,
            "case_count": values.get("case_count"),
            "objective_accuracy": values.get("objective_accuracy"),
            "valid_response_rate": values.get("valid_response_rate"),
            "strict_format_rate": values.get("strict_format_rate"),
        }
        for system, values in summary.items()
    ]
    with (output_dir / "objective_accuracy_summary.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "system",
                "case_count",
                "objective_accuracy",
                "valid_response_rate",
                "strict_format_rate",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
    (output_dir / "objective_accuracy_by_topic.json").write_text(
        json.dumps(category_rows, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    with (output_dir / "objective_accuracy_by_topic.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(category_rows[0]) if category_rows else [])
        if category_rows:
            writer.writeheader()
            writer.writerows(category_rows)
    detail_rows = objective_accuracy_detail_rows(scored)
    (output_dir / "objective_accuracy_report.html").write_text(
        render_html_report(
            {
                "Table 5.3a Objective factual accuracy": rows,
                "Objective factual accuracy by GOV.UK topic": category_rows,
                "Per-case objective accuracy details": detail_rows,
            }
        ),
        encoding="utf-8",
    )
    with (output_dir / "objective_accuracy_details.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "system",
                "case_id",
                "category",
                "objective_answer_correct",
                "objective_response_valid",
                "objective_response_format_valid",
                "objective_predicted_answer",
                "question",
                "objective_answer_type",
                "gold_answer",
                "generated_answer",
                "raw_generated_answer",
                "answer_type",
                "selected_tool",
            ],
        )
        writer.writeheader()
        writer.writerows(detail_rows)
    with (output_dir / "objective_accuracy_details.jsonl").open("w", encoding="utf-8") as file:
        for row in detail_rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
    wide_rows = objective_predictions_wide_rows(scored)
    with (output_dir / "objective_predictions_wide.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=list(wide_rows[0]) if wide_rows else [])
        if wide_rows:
            writer.writeheader()
            writer.writerows(wide_rows)
    print("Objective accuracy summary:")
    for row in rows:
        print(
            f"- {row['system']}: accuracy={row['objective_accuracy']}, "
            f"valid={row['valid_response_rate']}, cases={row['case_count']}"
        )
    print(f"Objective accuracy details: {output_dir / 'objective_accuracy_details.csv'}")


def objective_accuracy_detail_rows(scored: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for record in scored:
        metrics = dict(record.get("automatic_metrics") or {})
        state = dict(record.get("agent_state") or {})
        rows.append(
            {
                "system": record.get("system"),
                "case_id": record.get("case_id"),
                "category": record.get("category") or record.get("topic_slug"),
                "objective_answer_correct": metrics.get("objective_answer_correct"),
                "objective_response_valid": metrics.get("objective_response_valid"),
                "objective_response_format_valid": metrics.get(
                    "objective_response_format_valid"
                ),
                "objective_predicted_answer": metrics.get("objective_predicted_answer"),
                "question": record.get("question"),
                "objective_answer_type": record.get("objective_answer_type"),
                "gold_answer": record.get("gold_answer"),
                "generated_answer": record.get("answer"),
                "raw_generated_answer": record.get("raw_answer") or record.get("answer"),
                "answer_type": record.get("answer_type"),
                "selected_tool": state.get("selected_tool"),
            }
        )
    return sorted(rows, key=lambda row: (str(row["system"]), str(row["case_id"])))


def objective_predictions_wide_rows(scored: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return one comparison row per case with all four system predictions."""
    by_case: dict[str, dict[str, Any]] = {}
    for record in scored:
        case_id = str(record.get("case_id") or "")
        metrics = dict(record.get("automatic_metrics") or {})
        row = by_case.setdefault(
            case_id,
            {
                "case_id": case_id,
                "category": record.get("category") or record.get("topic_slug"),
                "gold_answer": record.get("gold_answer"),
            },
        )
        system = str(record.get("system") or "")
        row[f"{system}_answer"] = metrics.get("objective_predicted_answer")
        row[f"{system}_correct"] = metrics.get("objective_answer_correct")
        row[f"{system}_response_valid"] = metrics.get("objective_response_valid")
        row[f"{system}_strict_format"] = metrics.get("objective_response_format_valid")

    ordered = []
    for case_id in sorted(by_case):
        source = by_case[case_id]
        row = {
            "case_id": source["case_id"],
            "category": source["category"],
            "gold_answer": source["gold_answer"],
        }
        for system in SYSTEMS:
            for suffix in ["answer", "correct", "response_valid", "strict_format"]:
                key = f"{system}_{suffix}"
                row[key] = source.get(key)
        ordered.append(row)
    return ordered


def parse_run_judges_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run optional Chapter 5 LLM-as-judge tasks with progress output.")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--dataset-role", choices=["e1", "e2"], default="e1")
    parser.add_argument("--output-root", type=Path, default=CHAPTER5_ROOT)
    parser.add_argument("--tasks", default="direct")
    parser.add_argument("--judge-repeats", type=int, default=3)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--evaluator-provider", default=None)
    parser.add_argument("--evaluator-model", default=None)
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def parse_run_retrieval_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Chapter 5 retrieval-only and evidence-selection evaluation.")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--cases", type=Path, default=DEFAULT_E1_CASES)
    parser.add_argument("--output-root", type=Path, default=CHAPTER5_ROOT)
    parser.add_argument("--top-k", type=int, default=settings.default_top_k)
    parser.add_argument("--knowledge-base-id", default=None)
    parser.add_argument("--category-mode", choices=["none", "expected"], default="none")
    parser.add_argument("--limit", type=int, default=None)
    return parser.parse_args()


async def run_chapter5_retrieval(args: argparse.Namespace) -> Path:
    return await run_retrieval_evaluation(
        cases_path=args.cases,
        output_dir=args.output_root,
        run_id=resolve_run_id(args.run_id),
        top_k=args.top_k,
        knowledge_base_id=args.knowledge_base_id,
        category_mode=args.category_mode,
        limit=args.limit,
    )


def parse_full_chapter5_args(
    *,
    default_run_id: str = "thesis_ch5",
    default_systems: str | None = None,
    description: str = "Run the full Chapter 5 evaluation pipeline.",
) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--run-id", default=default_run_id)
    parser.add_argument("--output-root", type=Path, default=CHAPTER5_ROOT)
    parser.add_argument("--e1-cases", type=Path, default=DEFAULT_E1_CASES)
    parser.add_argument("--objective-cases", type=Path, default=DEFAULT_OBJECTIVE_CASES)
    parser.add_argument("--e2-cases", type=Path, default=DEFAULT_E2_CASES)
    parser.add_argument("--top-k", type=int, default=settings.default_top_k)
    parser.add_argument("--knowledge-base-id", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--systems", default=default_systems or ",".join(SYSTEMS))
    parser.add_argument("--generator-provider", default=None)
    parser.add_argument("--generator-model", default=None)
    parser.add_argument("--evaluator-provider", default=None)
    parser.add_argument("--evaluator-model", default=None)
    parser.add_argument("--judge-repeats", type=int, default=3)
    parser.add_argument(
        "--include-e2",
        dest="skip_e2",
        action="store_false",
        help="Run the legacy E2 scenario-control diagnostic (not a formal 5.4 table).",
    )
    parser.add_argument("--skip-e2", dest="skip_e2", action="store_true", help=argparse.SUPPRESS)
    parser.set_defaults(skip_e2=True)
    parser.add_argument("--skip-objective", action="store_true")
    parser.add_argument("--skip-ragas", action="store_true")
    parser.add_argument("--skip-judges", action="store_true")
    parser.add_argument("--dry-run-judges", action="store_true")
    return parser.parse_args()


async def run_full_chapter5(args: argparse.Namespace) -> Path:
    run_id = resolve_run_id(args.run_id)
    dataset_specs = [
        ("e1", args.e1_cases, None),
    ]
    if not args.skip_objective:
        dataset_specs.append((DATASET_OBJECTIVE, args.objective_cases, None))
    if not args.skip_e2:
        dataset_specs.append(("e2", args.e2_cases, None))

    for dataset_role, cases_path, base_cases_path in dataset_specs:
        print(f"[1/6] Validate {dataset_role}: {cases_path}")
        result = validate_dataset(
            cases_path=cases_path,
            dataset_role=dataset_role,
            base_cases_path=base_cases_path,
            limit=args.limit,
        )
        validation_dir = args.output_root / run_id / "dataset_validation" / dataset_role
        write_validation_outputs(result=result, output_dir=validation_dir)
        if result["error_count"]:
            raise RuntimeError(f"{dataset_role} dataset validation failed: {validation_dir}")

    for dataset_role, cases_path, _ in dataset_specs:
        print(f"[2/6] Run systems for {dataset_role}")
        await run_chapter5_systems(
            argparse.Namespace(
                run_id=run_id,
                cases=cases_path,
                dataset_role=dataset_role,
                output_root=args.output_root,
                systems=args.systems,
                top_k=args.top_k,
                knowledge_base_id=args.knowledge_base_id,
                limit=args.limit,
                rag_category_mode="none",
                agent_category_mode="none",
                generator_provider=args.generator_provider,
                generator_model=args.generator_model,
            )
        )

    for dataset_role, _, _ in dataset_specs:
        print(f"[3/6] Score outputs for {dataset_role}")
        score_chapter5_dataset(run_id=run_id, dataset_role=dataset_role, output_root=args.output_root)

    print("[4/6] Run retrieval-only evaluation for e1")
    await run_chapter5_retrieval(
        argparse.Namespace(
            run_id=run_id,
            cases=args.e1_cases,
            output_root=args.output_root,
            top_k=args.top_k,
            knowledge_base_id=args.knowledge_base_id,
            category_mode="none",
            limit=args.limit,
        )
    )

    if not args.skip_ragas:
        print("[5/6] Run RAGAS for e1")
        with model_settings(args.evaluator_provider, args.evaluator_model):
            run_ragas_scores(
                input_dir=args.output_root / run_id / "scored_outputs" / "e1",
                output_dir=args.output_root / run_id / "ragas",
                run_id="e1",
                metrics=THESIS_RAGAS_METRICS,
                dry_run=False,
            )
    else:
        print("[5/6] Skip RAGAS")

    if not args.skip_judges:
        print("[5/6] Run judges")
        validate_judge_repeats(judge_repeats=args.judge_repeats, skip_judge=False)
        llm_service = None if args.dry_run_judges else LLMService()
        available_roles = {dataset_role for dataset_role, _, _ in dataset_specs}
        judge_tasks_by_role = {}
        if "e2" in available_roles:
            judge_tasks_by_role["e2"] = ["clarification", "refusal", "agentic"]
        with model_settings(args.evaluator_provider, args.evaluator_model):
            for dataset_role, task_names in judge_tasks_by_role.items():
                for task_name in task_names:
                    judge_task = {
                        "direct": JUDGE_TASK_DIRECT_ANSWER,
                        "citation": JUDGE_TASK_CITATION_SUPPORT,
                        "clarification": JUDGE_TASK_CLARIFICATION,
                        "refusal": JUDGE_TASK_REFUSAL,
                        "agentic": JUDGE_TASK_AGENTIC_PROCESS,
                    }[task_name]
                    systems = ["agentic_rag"] if judge_task == JUDGE_TASK_AGENTIC_PROCESS else SYSTEMS
                    await judge_existing_outputs(
                        input_dir=args.output_root / run_id / "scored_outputs" / dataset_role,
                        output_dir=args.output_root / run_id / "judges",
                        run_id=f"{dataset_role}_{task_name}",
                        seed=7,
                        systems=systems,
                        dry_run=args.dry_run_judges,
                        judge_task=judge_task,
                        judge_repeats=args.judge_repeats,
                        llm_service=llm_service,
                    )
    else:
        print("[5/6] Skip judges")

    print("[6/6] Build report")
    return build_chapter5_report(
        run_id=run_id,
        output_root=args.output_root,
        ragas_scores_path=None,
        judge_dirs=None,
    )


def score_chapter5_dataset(*, run_id: str, dataset_role: str, output_root: Path) -> Path:
    system_outputs = output_root / run_id / "system_outputs" / dataset_role
    output_dir = output_root / run_id / "scored_outputs" / dataset_role
    prepare_run_directory(output_dir)
    cases = load_dataset_json(system_outputs / "dataset.json")
    records = load_frozen_outputs(system_outputs / "frozen_outputs.json")
    scored = score_outputs(cases=cases, records=records)
    write_scored_outputs(
        output_dir=output_dir,
        run_id=run_id,
        dataset_role=dataset_role,
        system_outputs=system_outputs,
        cases=cases,
        scored=scored,
    )
    return output_dir


async def run_judges(args: argparse.Namespace) -> list[Path]:
    validate_judge_repeats(judge_repeats=args.judge_repeats, skip_judge=False)
    run_id = resolve_run_id(args.run_id)
    scored_dir = args.output_root / run_id / "scored_outputs" / args.dataset_role
    requested = [item.strip() for item in args.tasks.split(",") if item.strip()]
    task_map = {
        "direct": JUDGE_TASK_DIRECT_ANSWER,
        "citation": JUDGE_TASK_CITATION_SUPPORT,
        "clarification": JUDGE_TASK_CLARIFICATION,
        "refusal": JUDGE_TASK_REFUSAL,
        "agentic": JUDGE_TASK_AGENTIC_PROCESS,
    }
    llm_service = None if args.dry_run else LLMService()
    paths: list[Path] = []
    with model_settings(args.evaluator_provider, args.evaluator_model):
        for task_name in requested:
            judge_task = task_map[task_name]
            systems = ["agentic_rag"] if judge_task == JUDGE_TASK_AGENTIC_PROCESS else SYSTEMS
            paths.append(
                await judge_existing_outputs(
                    input_dir=scored_dir,
                    output_dir=args.output_root / run_id / "judges",
                    run_id=f"{args.dataset_role}_{task_name}",
                    seed=args.seed,
                    systems=systems,
                    dry_run=args.dry_run,
                    judge_task=judge_task,
                    judge_repeats=args.judge_repeats,
                    llm_service=llm_service,
                )
            )
    return paths


def build_chapter5_report(
    *,
    run_id: str,
    output_root: Path,
    ragas_scores_path: Path | None,
    judge_dirs: list[Path] | None,
) -> Path:
    run_root = output_root / run_id
    report_dir = run_root / "report"
    prepare_run_directory(report_dir)
    e1_records = read_scored(run_root / "scored_outputs" / "e1")
    objective_records = read_scored(
        run_root / "scored_outputs" / DATASET_OBJECTIVE,
        required=False,
    )
    e2_records = read_scored(run_root / "scored_outputs" / "e2", required=False)
    judge_paths = judge_dirs or auto_judge_dirs(run_root)
    judge_scores = read_judge_scores(judge_paths)
    apply_judge_scores(e1_records, judge_scores)
    apply_judge_scores(e2_records, judge_scores)
    summary = build_chapter5_summary(
        e1_records=e1_records,
        objective_records=objective_records,
        e2_records=e2_records,
        ragas_scores=read_ragas_scores(resolve_ragas_scores_path(run_root, ragas_scores_path)),
        retrieval_scores=read_retrieval_scores(run_root),
    )
    tables = build_chapter5_tables(summary)
    (report_dir / "evaluation_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    write_tables(output_dir=report_dir / "tables", tables=tables)
    (report_dir / "report.html").write_text(render_html_report(tables), encoding="utf-8")
    (report_dir / "config.json").write_text(
        json.dumps(
            {
                "generated_at": datetime.now(UTC).isoformat(),
                "stage": "chapter5_report",
                "run_id": run_id,
                "ragas_scores": str(resolve_ragas_scores_path(run_root, ragas_scores_path))
                if resolve_ragas_scores_path(run_root, ragas_scores_path)
                else None,
                "judge_dirs": [str(path) for path in judge_paths],
                "retrieval_scores": str(run_root / "retrieval" / "e1" / "retrieval_scores.json")
                if (run_root / "retrieval" / "e1" / "retrieval_scores.json").exists()
                else None,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return report_dir


def resolve_ragas_scores_path(run_root: Path, path: Path | None) -> Path | None:
    if path is not None:
        return path
    default_path = run_root / "ragas" / "e1" / "ragas_scores.json"
    return default_path if default_path.exists() else None


def read_scored(path: Path, *, required: bool = True) -> list[dict[str, Any]]:
    scored_path = path / "scored_outputs.json"
    if not scored_path.exists():
        if required:
            raise FileNotFoundError(scored_path)
        return []
    return json.loads(scored_path.read_text(encoding="utf-8-sig"))


def read_ragas_scores(path: Path | None) -> list[dict[str, Any]]:
    if path is None:
        return []
    path = path / "ragas_scores.json" if path.is_dir() else path
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else []


def read_retrieval_scores(run_root: Path) -> list[dict[str, Any]]:
    path = run_root / "retrieval" / "e1" / "retrieval_scores.json"
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else []


def auto_judge_dirs(run_root: Path) -> list[Path]:
    judge_root = run_root / "judges"
    return sorted(path for path in judge_root.iterdir() if path.is_dir()) if judge_root.exists() else []


def read_judge_scores(paths: list[Path]) -> dict[tuple[str, str], dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for path in paths:
        scores_path = path / "judge_scores.json"
        key_path = path / "judge_blind_key.json"
        if not scores_path.exists() or not key_path.exists():
            continue
        scores = json.loads(scores_path.read_text(encoding="utf-8-sig"))
        blind_key = json.loads(key_path.read_text(encoding="utf-8-sig"))
        for item in scores:
            score = item.get("judge_score")
            if not score:
                continue
            review_id = str(item.get("review_id") or "")
            base_review_id = re.sub(r"_r\d+$", "", review_id)
            system = str(blind_key.get(review_id) or blind_key.get(base_review_id) or "")
            grouped.setdefault((str(item.get("case_id") or ""), system), []).append(score)
    return {key: mean_judge_rows(rows) for key, rows in grouped.items()}


def apply_judge_scores(records: list[dict[str, Any]], judge_scores: dict[tuple[str, str], dict[str, Any]]) -> None:
    for record in records:
        score = judge_scores.get((str(record.get("case_id") or ""), str(record.get("system") or "")))
        if not score:
            continue
        metrics = dict(record.get("automatic_metrics") or {})
        metrics["answer_correctness"] = score.get("answer_correctness", metrics.get("answer_correctness"))
        metrics["condition_accuracy"] = score.get("conditional_accuracy", metrics.get("condition_accuracy"))
        metrics["citation_precision"] = score.get("citation_precision", metrics.get("citation_precision"))
        metrics["citation_recall"] = score.get("citation_recall", metrics.get("citation_recall"))
        metrics["unsupported_claim_rate"] = score.get(
            "unsupported_claim_rate",
            metrics.get("unsupported_claim_rate"),
        )
        record["automatic_metrics"] = metrics


def mean_judge_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    keys = {key for row in rows for key, value in row.items() if isinstance(value, int | float)}
    return {key: mean_number(row.get(key) for row in rows) for key in keys}


def mean_number(values: Any) -> float | None:
    numeric = [float(value) for value in values if isinstance(value, int | float) and not isinstance(value, bool)]
    return round(sum(numeric) / len(numeric), 4) if numeric else None
