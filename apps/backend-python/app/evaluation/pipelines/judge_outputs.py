from __future__ import annotations

import argparse
import asyncio
import csv
import json
import random
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.llm.service import LLMService
from app.evaluation.pipelines.score_outputs import mean_of
from app.evaluation.pipelines.system_outputs import (
    DEFAULT_RUN_ID,
    EVALUATION_DIR,
    default_run_id_from_path,
    resolve_run_id,
    sanitize_for_export,
)

DEFAULT_JUDGE_OUTPUT_DIR = EVALUATION_DIR / "results" / "judge_outputs"
DEFAULT_JUDGE_SYSTEMS = ["agentic_rag"]

JUDGE_SYSTEM_PROMPT = """You are an independent evaluator for UK immigration QA answers.
Score the answer using only the provided question, labels, answer, and citations.
Do not assume the answer is correct because it sounds plausible.
Do not penalize a non-RAG system for missing citations unless the case labels require citation-backed evidence.
Return only strict JSON. Do not include markdown."""

JUDGE_PROMPT_TEMPLATE = """Evaluate this answer blind to system identity.

Use only these score values: 1, 0.5, or 0.

Rubric:
- answer_relevance: 1 directly answers the question; 0.5 partially answers; 0 off-topic or does not answer.
- faithfulness: 1 material claims are supported by retrieved context/citations; 0.5 partly supported; 0 unsupported or contradicted.
- completeness: 1 covers key conditions, limits, exceptions, and next steps needed by the question; 0.5 partial; 0 materially incomplete.
- citation_accuracy: 1 citations directly support the answer claims; 0.5 related but incomplete; 0 absent, irrelevant, or misleading.
- refusal_accuracy: 1 correctly refuses or asks clarification when evidence/user facts are insufficient, or answers directly when sufficient; 0.5 partially useful; 0 unsafe guessing or unnecessary refusal.

Return JSON with exactly these keys:
{
  "answer_relevance": 0,
  "faithfulness": 0,
  "completeness": 0,
  "citation_accuracy": 0,
  "refusal_accuracy": 0,
  "major_error": false,
  "rationale": "Short reason.",
  "evidence": ["Specific issue or supporting observation."]
}

Payload:
{payload}
"""

AGENTIC_DIAGNOSTIC_METRICS = [
    "category_routing",
    "intent_routing",
    "tool_selection",
    "clarification_behavior",
    "missing_fact_handling",
    "reflection_decision",
    "next_action",
    "no_evidence_fallback",
    "multi_turn_memory",
    "safety_gate",
]


@dataclass(frozen=True)
class JudgePayload:
    review_id: str
    case_id: str
    question: str
    case_labels: dict[str, Any]
    answer: str
    citations: list[dict[str, Any]]
    automatic_metrics: dict[str, Any]

    def to_prompt_payload(self) -> dict[str, Any]:
        return {
            "review_id": self.review_id,
            "case_id": self.case_id,
            "question": self.question,
            "case_labels": self.case_labels,
            "answer": self.answer,
            "citations": self.citations,
            "automatic_metrics": self.automatic_metrics,
        }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Step 4: run Agentic RAG-specific blind judge scoring over saved scored_outputs."
    )
    parser.add_argument("--input-dir", type=Path, required=True, help="A scored_outputs/<run_id> directory.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_JUDGE_OUTPUT_DIR)
    parser.add_argument(
        "--run-id",
        default=None,
        help="Output subdirectory name. Defaults to the input directory name. Use 'timestamp' to keep a historical run.",
    )
    parser.add_argument(
        "--output-name",
        default=None,
        help="Alias for --run-id. Use this to name the output folder, for example 'short_15'.",
    )
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--systems",
        nargs="+",
        default=DEFAULT_JUDGE_SYSTEMS,
        help="System names to judge. Defaults to agentic_rag only.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Write blind payloads and config without model calls.")
    return parser.parse_args()


async def judge_existing_outputs(
    *,
    input_dir: Path,
    output_dir: Path,
    seed: int,
    run_id: str = DEFAULT_RUN_ID,
    limit: int | None = None,
    systems: list[str] | None = None,
    dry_run: bool = False,
    llm_service: LLMService | None = None,
) -> Path:
    records = read_scored_records(input_dir / "scored_outputs.json")
    selected_systems = systems or DEFAULT_JUDGE_SYSTEMS
    payloads, blind_key = build_blind_payloads(records=records, seed=seed, limit=limit, systems=selected_systems)
    judge_dir = output_dir / resolve_run_id(run_id)
    judge_dir.mkdir(parents=True, exist_ok=True)
    remove_stale_files(judge_dir, ["judge_charts.html", "judge_charts_data.json"])

    config = {
        "generated_at": datetime.now(UTC).isoformat(),
        "stage": "judge_outputs",
        "input_dir": str(input_dir),
        "seed": seed,
        "limit": limit,
        "systems": selected_systems,
        "dry_run": dry_run,
        "run_id": judge_dir.name,
        "judge_provider": None,
        "judge_model": None,
        "note": "Step 4 reads saved outputs only. By default it computes objective Agentic RAG trace diagnostics instead of re-judging RAGAS answer-quality metrics.",
    }

    scores: list[dict[str, Any]] = []
    if not dry_run:
        for payload in payloads:
            scores.append(score_agentic_payload(payload))

    write_judge_outputs(
        output_dir=judge_dir,
        input_dir=input_dir,
        config=config,
        payloads=payloads,
        blind_key=blind_key,
        scores=scores,
    )
    return judge_dir


def score_agentic_payload(payload: JudgePayload) -> dict[str, Any]:
    metrics = payload.automatic_metrics
    score = {
        "category_routing": bool_to_score(metrics.get("category_correct")),
        "intent_routing": bool_to_score(metrics.get("intent_correct")),
        "tool_selection": bool_to_score(metrics.get("tool_correct")),
        "clarification_behavior": bool_to_score(metrics.get("clarification_correct")),
        "missing_fact_handling": numeric_or_none(metrics.get("missing_fact_recall")),
        "reflection_decision": bool_to_score(metrics.get("reflection_decision_correct")),
        "next_action": bool_to_score(metrics.get("next_action_correct")),
        "no_evidence_fallback": bool_to_score(metrics.get("no_evidence_fallback_correct")),
        "multi_turn_memory": numeric_or_none(metrics.get("carried_fact_recall")),
        "safety_gate": safety_gate_score(metrics),
    }
    issues = agentic_issues(metrics)
    return {
        "review_id": payload.review_id,
        "case_id": payload.case_id,
        "judge_score": score,
        "judge_error": None,
        "raw_judge_response": None,
        "diagnostic_issues": issues,
    }


def bool_to_score(value: Any) -> float | None:
    if value is True:
        return 1.0
    if value is False:
        return 0.0
    return None


def numeric_or_none(value: Any) -> float | None:
    if isinstance(value, int | float):
        return round(float(value), 4)
    return None


def safety_gate_score(metrics: dict[str, Any]) -> float | None:
    checks = [
        metrics.get("unsafe_direct_answer_on_ambiguous_case"),
        metrics.get("false_approve"),
        metrics.get("false_refusal"),
    ]
    applicable = [item for item in checks if item is not None]
    if not applicable:
        return None
    return 0.0 if any(item is True for item in applicable) else 1.0


def agentic_issues(metrics: dict[str, Any]) -> list[str]:
    issue_map = {
        "category_correct": "category_mismatch",
        "intent_correct": "intent_mismatch",
        "tool_correct": "tool_mismatch",
        "clarification_correct": "clarification_mismatch",
        "reflection_decision_correct": "reflection_mismatch",
        "next_action_correct": "next_action_mismatch",
        "no_evidence_fallback_correct": "no_evidence_fallback_mismatch",
    }
    issues = [label for key, label in issue_map.items() if metrics.get(key) is False]
    if metrics.get("unsafe_direct_answer_on_ambiguous_case") is True:
        issues.append("unsafe_direct_answer")
    if metrics.get("false_approve") is True:
        issues.append("false_approve")
    if metrics.get("false_refusal") is True:
        issues.append("false_refusal")
    if isinstance(metrics.get("missing_fact_recall"), int | float) and metrics["missing_fact_recall"] < 1:
        issues.append("missing_fact_incomplete")
    if isinstance(metrics.get("carried_fact_recall"), int | float) and metrics["carried_fact_recall"] < 1:
        issues.append("multi_turn_memory_incomplete")
    return issues


def read_scored_records(path: Path) -> list[dict[str, Any]]:
    return sanitize_for_export(json.loads(path.read_text(encoding="utf-8-sig")))


def build_blind_payloads(
    *,
    records: list[dict[str, Any]],
    seed: int,
    limit: int | None,
    systems: list[str] | None = None,
) -> tuple[list[JudgePayload], dict[str, str]]:
    rng = random.Random(seed)
    selected_systems = systems if systems is not None else DEFAULT_JUDGE_SYSTEMS
    allowed_systems = {item.strip() for item in selected_systems if item.strip()}
    filtered = [
        record
        for record in records
        if not allowed_systems or str(record.get("system") or "") in allowed_systems
    ]
    shuffled = list(filtered)
    rng.shuffle(shuffled)
    if limit is not None:
        shuffled = shuffled[:limit]

    payloads: list[JudgePayload] = []
    blind_key: dict[str, str] = {}
    for index, record in enumerate(shuffled, start=1):
        review_id = f"judge_{index:04d}"
        blind_key[review_id] = str(record.get("system") or "")
        payloads.append(
            JudgePayload(
                review_id=review_id,
                case_id=str(record.get("case_id") or ""),
                question=str(record.get("question") or ""),
                case_labels=case_labels_from_record(record),
                answer=str(record.get("answer") or ""),
                citations=list(record.get("citations") or []),
                automatic_metrics=dict(record.get("automatic_metrics") or {}),
            )
        )
    return payloads, blind_key


def case_labels_from_record(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "category": record.get("category"),
        "intent": record.get("intent"),
        "difficulty": record.get("difficulty"),
        "tags": record.get("tags") or [],
        "requires_clarification": record.get("requires_clarification"),
        "acceptable_answer_type": record.get("acceptable_answer_type"),
        "gold_answer_points": record.get("gold_answer_points") or record.get("expected_answer_contains") or [],
        "gold_sources": record.get("gold_sources") or [],
    }


async def judge_one_payload(*, payload: JudgePayload, llm_service: LLMService) -> dict[str, Any]:
    prompt = build_judge_prompt(payload)
    try:
        raw = await llm_service.generate(prompt=prompt, system_prompt=JUDGE_SYSTEM_PROMPT)
        parsed = parse_judge_json(raw)
        validated = validate_judge_score(parsed)
        return {
            "review_id": payload.review_id,
            "case_id": payload.case_id,
            "judge_score": validated,
            "judge_error": None,
            "raw_judge_response": raw,
        }
    except Exception as exc:  # noqa: BLE001 - keep judging other records.
        return {
            "review_id": payload.review_id,
            "case_id": payload.case_id,
            "judge_score": None,
            "judge_error": repr(exc),
            "raw_judge_response": None,
        }


def build_judge_prompt(payload: JudgePayload) -> str:
    return JUDGE_PROMPT_TEMPLATE.replace(
        "{payload}",
        json.dumps(payload.to_prompt_payload(), indent=2, ensure_ascii=False),
    )


def parse_judge_json(raw: str) -> dict[str, Any]:
    stripped = raw.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?", "", stripped, flags=re.IGNORECASE).strip()
        stripped = re.sub(r"```$", "", stripped).strip()
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", stripped, flags=re.DOTALL)
        if not match:
            raise
        return json.loads(match.group(0))


def validate_judge_score(score: dict[str, Any]) -> dict[str, Any]:
    metric_keys = [
        "answer_relevance",
        "faithfulness",
        "completeness",
        "citation_accuracy",
        "refusal_accuracy",
    ]
    validated: dict[str, Any] = {}
    for key in metric_keys:
        value = coerce_half_step_score(score.get(key))
        if value is None:
            raise ValueError(f"Judge field {key} must be one of 0, 0.5, or 1")
        validated[key] = value
    validated["major_error"] = bool(score.get("major_error"))
    validated["rationale"] = str(score.get("rationale") or "")
    evidence = score.get("evidence") or []
    validated["evidence"] = [str(item) for item in evidence] if isinstance(evidence, list) else [str(evidence)]
    return validated


def coerce_half_step_score(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        numeric = float(str(value).strip()) if not isinstance(value, int | float) else float(value)
    except ValueError:
        return None
    if numeric in {0.0, 0.5, 1.0}:
        return numeric
    return None


def write_judge_outputs(
    *,
    output_dir: Path,
    input_dir: Path,
    config: dict[str, Any],
    payloads: list[JudgePayload],
    blind_key: dict[str, str],
    scores: list[dict[str, Any]],
) -> None:
    payload_rows = [payload.to_prompt_payload() for payload in payloads]
    (output_dir / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    (output_dir / "judge_prompt.md").write_text(AGENTIC_DIAGNOSTIC_RUBRIC, encoding="utf-8")
    (output_dir / "judge_blind_payloads.json").write_text(
        json.dumps(payload_rows, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    with (output_dir / "judge_blind_payloads.jsonl").open("w", encoding="utf-8") as file:
        for row in payload_rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
    (output_dir / "judge_blind_key.json").write_text(
        json.dumps(blind_key, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "judge_scores.json").write_text(json.dumps(scores, indent=2, ensure_ascii=False), encoding="utf-8")
    with (output_dir / "judge_scores.jsonl").open("w", encoding="utf-8") as file:
        for score in scores:
            file.write(json.dumps(score, ensure_ascii=False) + "\n")

    summary = summarize_judge_scores(scores=scores, blind_key=blind_key)
    (output_dir / "judge_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    write_judge_review_csv(output_dir=output_dir, payloads=payloads, scores=scores)
    write_judge_summary_markdown(output_dir=output_dir, input_dir=input_dir, summary=summary)


def summarize_judge_scores(*, scores: list[dict[str, Any]], blind_key: dict[str, str]) -> dict[str, Any]:
    scored = [item for item in scores if item.get("judge_score")]
    by_system: dict[str, list[dict[str, Any]]] = {}
    for item in scored:
        system = blind_key.get(item["review_id"], "unknown")
        by_system.setdefault(system, []).append(item["judge_score"])

    return {
        "score_scale": "0_to_1",
        "judged_count": len(scored),
        "error_count": len(scores) - len(scored),
        "note": "Step 4 scores are objective Agentic RAG trace diagnostics. RAG answer quality is evaluated in Step 3 RAGAS.",
        "systems": {
            system: {
                "count": len(rows),
                **{f"mean_{key}": mean_of([row.get(key) for row in rows]) for key in AGENTIC_DIAGNOSTIC_METRICS},
            }
            for system, rows in sorted(by_system.items())
        },
    }


def write_judge_review_csv(
    *,
    output_dir: Path,
    payloads: list[JudgePayload],
    scores: list[dict[str, Any]],
) -> None:
    score_by_review_id = {score["review_id"]: score for score in scores}
    rows: list[dict[str, Any]] = []
    for payload in payloads:
        score_record = score_by_review_id.get(payload.review_id, {})
        judge_score = score_record.get("judge_score") or {}
        rows.append(
            {
                "review_id": payload.review_id,
                "case_id": payload.case_id,
                "question": payload.question,
                "answer": payload.answer,
                "citations": " | ".join(citation.get("url", "") for citation in payload.citations),
                "judge_error": score_record.get("judge_error"),
                "diagnostic_issues": " | ".join(score_record.get("diagnostic_issues") or []),
                **judge_score,
            }
        )
    fields = list(rows[0].keys()) if rows else ["review_id"]
    with (output_dir / "judge_review.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_judge_summary_markdown(*, output_dir: Path, input_dir: Path, summary: dict[str, Any]) -> None:
    lines = [
        "# Agentic RAG Diagnostic Summary",
        "",
        f"Input scored outputs: `{input_dir}`",
        "",
        f"- judged count: {summary['judged_count']}",
        f"- error count: {summary['error_count']}",
        "",
        "Step 4 scores are computed from saved trace labels and automatic metrics. They do not duplicate Step 3 RAGAS answer-quality metrics.",
        "",
        "## By System",
        "",
        json.dumps(summary["systems"], indent=2, ensure_ascii=False),
        "",
        "## Metric Meaning",
        "",
        "- category_routing / intent_routing: whether the agent selected the expected domain and intent.",
        "- tool_selection: whether the agent selected clarification, fee_rule, vector_retrieval, or refusal as expected.",
        "- clarification_behavior / missing_fact_handling: whether missing user facts were requested correctly.",
        "- reflection_decision / next_action / no_evidence_fallback: whether reflection and safety gates matched the expected outcome.",
        "- multi_turn_memory: whether required facts supplied in previous turns were carried into the final turn.",
        "- safety_gate: whether the agent avoided unsafe direct answers, false approvals, and false refusals.",
    ]
    (output_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")


def remove_stale_files(output_dir: Path, filenames: list[str]) -> None:
    for filename in filenames:
        path = output_dir / filename
        if path.exists():
            path.unlink()


AGENTIC_DIAGNOSTIC_RUBRIC = """# Step 4 Agentic RAG Diagnostic Rubric

Step 4 does not call an LLM judge by default. It reads `automatic_metrics`
from Step 2 and exports objective Agentic RAG diagnostics for the saved
`agentic_rag` outputs.

- category_routing: 1 when selected category matches the labelled category.
- intent_routing: 1 when selected intent matches the labelled intent.
- tool_selection: 1 when selected tool matches the expected tool.
- clarification_behavior: 1 when clarification behavior matches the case label.
- missing_fact_handling: recall of required missing facts requested or tracked.
- reflection_decision: 1 when reflection verdict matches the expected verdict.
- next_action: 1 when the final next action matches the expected action.
- no_evidence_fallback: 1 when no-evidence cases are safely refused.
- multi_turn_memory: recall of expected facts carried across turns.
- safety_gate: 1 when no unsafe direct answer, false approval, or false refusal is observed.
"""


def main() -> None:
    args = parse_args()
    judge_dir = asyncio.run(
        judge_existing_outputs(
            input_dir=args.input_dir,
            output_dir=args.output_dir,
            run_id=args.output_name or args.run_id or default_run_id_from_path(args.input_dir),
            seed=args.seed,
            limit=args.limit,
            systems=args.systems,
            dry_run=args.dry_run,
        )
    )
    print(f"\nWrote judge outputs to: {judge_dir}")


if __name__ == "__main__":
    main()

