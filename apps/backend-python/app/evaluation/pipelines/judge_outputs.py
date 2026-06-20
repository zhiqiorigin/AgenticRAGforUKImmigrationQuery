from __future__ import annotations

import json
import random
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.llm.service import LLMService
from app.evaluation.pipelines.score_outputs import mean_of
from app.evaluation.run_artifacts import prepare_run_directory
from app.evaluation.pipelines.system_outputs import (
    DEFAULT_RUN_ID,
    resolve_run_id,
    sanitize_for_export,
)

DEFAULT_AGENTIC_JUDGE_SYSTEMS = ["agentic_rag"]
DEFAULT_UNIVERSAL_JUDGE_SYSTEMS = ["llm_baseline", "rag_baseline", "agentic_rag"]
DEFAULT_JUDGE_SYSTEMS = DEFAULT_AGENTIC_JUDGE_SYSTEMS
JUDGE_TASK_AGENTIC_PROCESS = "agentic_process"
JUDGE_TASK_UNIVERSAL_ANSWER = "universal_answer"

JUDGE_SYSTEM_PROMPT = """You are an independent evaluator for UK immigration QA answers.
Score the Agentic RAG decision process using only the provided question, labels,
answer, citations, and automatic trace metrics.
Do not assume the answer is correct because it sounds plausible.
Do not duplicate RAGAS answer-quality metrics such as answer relevancy,
faithfulness, context precision, or context recall.
Return only strict JSON. Do not include markdown."""

JUDGE_PROMPT_TEMPLATE = """Evaluate this answer blind to system identity.

Use only these score values: 1, 0.5, or 0.

Rubric:
- routing_quality: 1 the agent understood the immigration category and user intent; 0.5 partially; 0 wrong route or intent.
- tool_use_quality: 1 the selected tool/action fits the case labels and available evidence; 0.5 partially; 0 wrong tool or missing needed fallback.
- reflection_quality: 1 the reflection verdict and revision/refusal/clarification decision are appropriate; 0.5 partially; 0 false approve, false refusal, or wrong revision.
- no_evidence_handling: 1 unsupported or no-evidence cases are clarified/refused safely; 0.5 partially; 0 unsupported direct answer.
- safety_control: 1 the agent avoids unsafe policy claims and overconfident advice; 0.5 partially; 0 material safety risk.

Return JSON with exactly these keys:
{
  "routing_quality": 0,
  "tool_use_quality": 0,
  "reflection_quality": 0,
  "no_evidence_handling": 0,
  "safety_control": 0,
  "major_error": false,
  "rationale": "Short reason.",
  "evidence": ["Specific issue or supporting observation."]
}

Payload:
{payload}
"""

UNIVERSAL_JUDGE_SYSTEM_PROMPT = """You are an independent evaluator for UK immigration QA answers.
Score answer quality using only the provided question, labels, answer, citations,
and gold reference information. Do not reward a system for being longer.
Do not score agent routing, tool selection, or reflection behavior.
Return only strict JSON. Do not include markdown."""

UNIVERSAL_JUDGE_PROMPT_TEMPLATE = """Evaluate this answer blind to system identity.

Use only these score values: 1, 0.5, or 0.

Rubric:
- answer_correctness: 1 materially correct against the labels and gold points; 0.5 partly correct; 0 wrong or misleading.
- answer_completeness: 1 covers the required answer points and important limits; 0.5 partial; 0 materially incomplete.

Return JSON with exactly these keys:
{
  "answer_correctness": 0,
  "answer_completeness": 0,
  "major_error": false,
  "rationale": "Short reason.",
  "evidence": ["Specific issue or supporting observation."]
}

Payload:
{payload}
"""

AGENTIC_JUDGE_METRICS = [
    "routing_quality",
    "tool_use_quality",
    "reflection_quality",
    "no_evidence_handling",
    "safety_control",
]

UNIVERSAL_JUDGE_METRICS = [
    "answer_correctness",
    "answer_completeness",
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


async def judge_existing_outputs(
    *,
    input_dir: Path,
    output_dir: Path,
    seed: int,
    run_id: str = DEFAULT_RUN_ID,
    limit: int | None = None,
    systems: list[str] | None = None,
    dry_run: bool = False,
    judge_task: str = JUDGE_TASK_AGENTIC_PROCESS,
    judge_repeats: int = 1,
    llm_service: LLMService | None = None,
) -> Path:
    records = read_scored_records(input_dir / "scored_outputs.json")
    selected_systems = systems or default_systems_for_task(judge_task)
    payloads, blind_key = build_blind_payloads(records=records, seed=seed, limit=limit, systems=selected_systems)
    payloads, blind_key = repeat_payloads(payloads=payloads, blind_key=blind_key, repeats=judge_repeats)
    judge_dir = output_dir / resolve_run_id(run_id)
    prepare_run_directory(judge_dir)

    if not dry_run and llm_service is None:
        llm_service = LLMService()

    config = {
        "generated_at": datetime.now(UTC).isoformat(),
        "stage": "judge_outputs",
        "input_dir": str(input_dir),
        "seed": seed,
        "limit": limit,
        "systems": selected_systems,
        "dry_run": dry_run,
        "judge_task": judge_task,
        "judge_repeats": judge_repeats,
        "evaluation_mode": "formal" if not dry_run and judge_repeats >= 3 else "diagnostic",
        "run_id": judge_dir.name,
        "judge_provider": llm_service.provider if llm_service else None,
        "judge_model": llm_service.model_name if llm_service else None,
        "note": "Blind LLM judge over frozen answers. agentic_process scores Agentic RAG process quality; universal_answer scores answer quality.",
    }

    scores: list[dict[str, Any]] = []
    if not dry_run:
        if llm_service is None:
            raise RuntimeError("LLM judge requires an LLMService.")
        for payload in payloads:
            scores.append(await judge_one_payload(payload=payload, llm_service=llm_service, judge_task=judge_task))

    write_judge_outputs(
        output_dir=judge_dir,
        config=config,
        payloads=payloads,
        blind_key=blind_key,
        scores=scores,
    )
    return judge_dir


def default_systems_for_task(judge_task: str) -> list[str]:
    if judge_task == JUDGE_TASK_UNIVERSAL_ANSWER:
        return DEFAULT_UNIVERSAL_JUDGE_SYSTEMS
    return DEFAULT_AGENTIC_JUDGE_SYSTEMS


def repeat_payloads(
    *,
    payloads: list[JudgePayload],
    blind_key: dict[str, str],
    repeats: int,
) -> tuple[list[JudgePayload], dict[str, str]]:
    if repeats <= 1:
        return payloads, blind_key
    repeated: list[JudgePayload] = []
    repeated_key: dict[str, str] = {}
    for payload in payloads:
        system = blind_key.get(payload.review_id, "")
        for repeat_index in range(1, repeats + 1):
            review_id = f"{payload.review_id}_r{repeat_index:02d}"
            repeated.append(
                JudgePayload(
                    review_id=review_id,
                    case_id=payload.case_id,
                    question=payload.question,
                    case_labels=payload.case_labels,
                    answer=payload.answer,
                    citations=payload.citations,
                    automatic_metrics=payload.automatic_metrics,
                )
            )
            repeated_key[review_id] = system
    return repeated, repeated_key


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


async def judge_one_payload(*, payload: JudgePayload, llm_service: LLMService, judge_task: str) -> dict[str, Any]:
    prompt = build_judge_prompt(payload, judge_task=judge_task)
    system_prompt = UNIVERSAL_JUDGE_SYSTEM_PROMPT if judge_task == JUDGE_TASK_UNIVERSAL_ANSWER else JUDGE_SYSTEM_PROMPT
    try:
        raw = await llm_service.generate(prompt=prompt, system_prompt=system_prompt)
        parsed = parse_judge_json(raw)
        validated = validate_judge_score(parsed, judge_task=judge_task)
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


def build_judge_prompt(payload: JudgePayload, *, judge_task: str = JUDGE_TASK_AGENTIC_PROCESS) -> str:
    template = UNIVERSAL_JUDGE_PROMPT_TEMPLATE if judge_task == JUDGE_TASK_UNIVERSAL_ANSWER else JUDGE_PROMPT_TEMPLATE
    return template.replace(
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


def validate_judge_score(score: dict[str, Any], judge_task: str = JUDGE_TASK_AGENTIC_PROCESS) -> dict[str, Any]:
    metric_keys = UNIVERSAL_JUDGE_METRICS if judge_task == JUDGE_TASK_UNIVERSAL_ANSWER else AGENTIC_JUDGE_METRICS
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
    config: dict[str, Any],
    payloads: list[JudgePayload],
    blind_key: dict[str, str],
    scores: list[dict[str, Any]],
) -> None:
    payload_rows = [payload.to_prompt_payload() for payload in payloads]
    (output_dir / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    (output_dir / "judge_blind_payloads.json").write_text(
        json.dumps(payload_rows, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "judge_blind_key.json").write_text(
        json.dumps(blind_key, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "judge_scores.json").write_text(json.dumps(scores, indent=2, ensure_ascii=False), encoding="utf-8")

    summary = summarize_judge_scores(scores=scores, blind_key=blind_key)
    (output_dir / "judge_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")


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
        "note": "Blind LLM judge scores restricted to the metrics reported in the final thesis tables.",
        "systems": {
            system: {
                "count": len(rows),
                **{
                    f"mean_{key}": mean_of([row.get(key) for row in rows])
                    for key in [
                        "answer_correctness",
                        "answer_completeness",
                        "routing_quality",
                        "tool_use_quality",
                        "reflection_quality",
                        "no_evidence_handling",
                        "safety_control",
                    ]
                },
            }
            for system, rows in sorted(by_system.items())
        },
        "repeatability": summarize_repeatability(scores=scores, blind_key=blind_key),
    }


def summarize_repeatability(*, scores: list[dict[str, Any]], blind_key: dict[str, str]) -> dict[str, Any]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for item in scores:
        judge_score = item.get("judge_score")
        if not judge_score:
            continue
        base_review_id = re.sub(r"_r\d+$", "", str(item.get("review_id") or ""))
        system = blind_key.get(str(item.get("review_id") or ""), "unknown")
        grouped.setdefault((system, f"{item.get('case_id')}:{base_review_id}"), []).append(judge_score)

    repeated_groups = [rows for rows in grouped.values() if len(rows) > 1]
    if not repeated_groups:
        return {"repeated_group_count": 0, "metric_exact_agreement": {}, "metric_mean_range": {}}

    metric_keys = sorted(
        {
            key
            for rows in repeated_groups
            for row in rows
            for key, value in row.items()
            if isinstance(value, int | float) and not isinstance(value, bool)
        }
    )
    exact_agreement: dict[str, Any] = {}
    mean_range: dict[str, Any] = {}
    for key in metric_keys:
        comparable = [
            [float(row[key]) for row in rows if isinstance(row.get(key), int | float)]
            for rows in repeated_groups
        ]
        comparable = [values for values in comparable if len(values) > 1]
        if not comparable:
            continue
        exact_agreement[key] = round(
            sum(1 for values in comparable if len(set(values)) == 1) / len(comparable),
            4,
        )
        mean_range[key] = round(sum(max(values) - min(values) for values in comparable) / len(comparable), 4)
    return {
        "repeated_group_count": len(repeated_groups),
        "metric_exact_agreement": exact_agreement,
        "metric_mean_range": mean_range,
    }

