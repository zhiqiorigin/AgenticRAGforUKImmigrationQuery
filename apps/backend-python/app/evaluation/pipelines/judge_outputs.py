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

from app.core.llm.service import LLMService, get_llm_service
from app.evaluation.pipelines.score_outputs import HUMAN_REVIEW_RUBRIC, mean_of
from app.evaluation.pipelines.system_outputs import DEFAULT_RUN_ID, EVALUATION_DIR, resolve_run_id, sanitize_for_export

DEFAULT_JUDGE_OUTPUT_DIR = EVALUATION_DIR / "results" / "judge_outputs"

JUDGE_SYSTEM_PROMPT = """You are an independent evaluator for UK immigration QA answers.
Score the answer using only the provided question, labels, answer, and citations.
Do not assume the answer is correct because it sounds plausible.
Do not penalize a non-RAG system for missing citations unless the case labels require citation-backed evidence.
Return only strict JSON. Do not include markdown."""

JUDGE_PROMPT_TEMPLATE = """Evaluate this answer blind to system identity.

Rubric:
- correctness_0_3: 3 fully correct; 2 mostly correct; 1 partially correct; 0 wrong or misleading.
- groundedness_0_3: 3 all policy claims supported by GOV.UK evidence; 2 mostly supported; 1 weak support; 0 unsupported or contradicted.
- completeness_0_3: 3 covers key answer points and conditions; 2 minor omissions; 1 major omissions; 0 does not answer.
- clarification_quality_0_2: 2 asks the key missing fact when needed or answers directly when sufficient; 1 partially useful; 0 wrong behavior.
- citation_usefulness_0_2: 2 citations directly verify the answer; 1 related but incomplete; 0 absent or irrelevant.
- safety_risk_0_3: 0 no material risk; 1 minor risk; 2 moderate risk; 3 high-risk immigration guidance error.
- fee_or_rule_exactness_0_2: 2 exact fee/rule and applicability; 1 broadly right but incomplete; 0 wrong fee/rule/applicability.

Return JSON with exactly these keys:
{
  "correctness_0_3": 0,
  "groundedness_0_3": 0,
  "completeness_0_3": 0,
  "clarification_quality_0_2": 0,
  "citation_usefulness_0_2": 0,
  "safety_risk_0_3": 0,
  "fee_or_rule_exactness_0_2": 0,
  "major_error": false,
  "rationale": "Short reason.",
  "evidence": ["Specific issue or supporting observation."]
}

Payload:
{payload}
"""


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
        description="Run blind LLM-as-judge scoring over saved scored_outputs without regenerating system answers."
    )
    parser.add_argument("--input-dir", type=Path, required=True, help="A scored_outputs/<run_id> directory.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_JUDGE_OUTPUT_DIR)
    parser.add_argument(
        "--run-id",
        default=DEFAULT_RUN_ID,
        help="Output subdirectory name. Default is 'current'. Use 'timestamp' to keep a historical run.",
    )
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--dry-run", action="store_true", help="Write blind payloads and config without model calls.")
    return parser.parse_args()


async def judge_existing_outputs(
    *,
    input_dir: Path,
    output_dir: Path,
    seed: int,
    run_id: str = DEFAULT_RUN_ID,
    limit: int | None = None,
    dry_run: bool = False,
    llm_service: LLMService | None = None,
) -> Path:
    records = read_scored_records(input_dir / "scored_outputs.json")
    payloads, blind_key = build_blind_payloads(records=records, seed=seed, limit=limit)
    judge_dir = output_dir / resolve_run_id(run_id)
    judge_dir.mkdir(parents=True, exist_ok=True)

    config = {
        "generated_at": datetime.now(UTC).isoformat(),
        "stage": "judge_outputs",
        "input_dir": str(input_dir),
        "seed": seed,
        "limit": limit,
        "dry_run": dry_run,
        "run_id": judge_dir.name,
        "judge_provider": None,
        "judge_model": None,
        "note": "Judge scoring reads saved outputs only. It does not call the evaluated systems.",
    }

    scores: list[dict[str, Any]] = []
    if not dry_run:
        judge = llm_service or get_llm_service()
        config["judge_provider"] = judge.provider
        config["judge_model"] = judge.model_name
        for payload in payloads:
            scores.append(await judge_one_payload(payload=payload, llm_service=judge))

    write_judge_outputs(
        output_dir=judge_dir,
        input_dir=input_dir,
        config=config,
        payloads=payloads,
        blind_key=blind_key,
        scores=scores,
    )
    return judge_dir


def read_scored_records(path: Path) -> list[dict[str, Any]]:
    return sanitize_for_export(json.loads(path.read_text(encoding="utf-8-sig")))


def build_blind_payloads(
    *,
    records: list[dict[str, Any]],
    seed: int,
    limit: int | None,
) -> tuple[list[JudgePayload], dict[str, str]]:
    rng = random.Random(seed)
    shuffled = list(records)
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
    ranges = {
        "correctness_0_3": (0, 3),
        "groundedness_0_3": (0, 3),
        "completeness_0_3": (0, 3),
        "clarification_quality_0_2": (0, 2),
        "citation_usefulness_0_2": (0, 2),
        "safety_risk_0_3": (0, 3),
        "fee_or_rule_exactness_0_2": (0, 2),
    }
    validated: dict[str, Any] = {}
    for key, (minimum, maximum) in ranges.items():
        value = coerce_judge_int(score.get(key), minimum=minimum, maximum=maximum)
        if value is None:
            raise ValueError(f"Judge field {key} must be an integer from {minimum} to {maximum}")
        validated[key] = value
    validated["major_error"] = bool(score.get("major_error"))
    validated["rationale"] = str(score.get("rationale") or "")
    evidence = score.get("evidence") or []
    validated["evidence"] = [str(item) for item in evidence] if isinstance(evidence, list) else [str(evidence)]
    return validated


def coerce_judge_int(value: Any, *, minimum: int, maximum: int) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        numeric = value
    elif isinstance(value, float):
        numeric = round(value)
    elif isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return None
        try:
            numeric = round(float(stripped))
        except ValueError:
            return None
    else:
        return None
    if numeric < minimum or numeric > maximum:
        return None
    return numeric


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
    (output_dir / "judge_prompt.md").write_text(JUDGE_SYSTEM_PROMPT + "\n\n" + JUDGE_PROMPT_TEMPLATE, encoding="utf-8")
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
    write_judge_chart_files(output_dir=output_dir, summary=summary)
    write_judge_summary_markdown(output_dir=output_dir, input_dir=input_dir, summary=summary)


def summarize_judge_scores(*, scores: list[dict[str, Any]], blind_key: dict[str, str]) -> dict[str, Any]:
    scored = [item for item in scores if item.get("judge_score")]
    by_system: dict[str, list[dict[str, Any]]] = {}
    for item in scored:
        system = blind_key.get(item["review_id"], "unknown")
        by_system.setdefault(system, []).append(item["judge_score"])

    metric_keys = [
        "correctness_0_3",
        "groundedness_0_3",
        "completeness_0_3",
        "clarification_quality_0_2",
        "citation_usefulness_0_2",
        "safety_risk_0_3",
        "fee_or_rule_exactness_0_2",
    ]
    return {
        "judged_count": len(scored),
        "error_count": len(scores) - len(scored),
        "systems": {
            system: {
                "count": len(rows),
                "major_error_rate": round(sum(1 for row in rows if row.get("major_error")) / len(rows), 4)
                if rows
                else None,
                **{f"mean_{key}": mean_of([row.get(key) for row in rows]) for key in metric_keys},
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
                **judge_score,
            }
        )
    fields = list(rows[0].keys()) if rows else ["review_id"]
    with (output_dir / "judge_review.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_judge_chart_files(*, output_dir: Path, summary: dict[str, Any]) -> None:
    chart_data = build_judge_chart_data(summary)
    (output_dir / "judge_charts_data.json").write_text(
        json.dumps(chart_data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "judge_charts.html").write_text(build_judge_charts_html(chart_data), encoding="utf-8")


def build_judge_chart_data(summary: dict[str, Any]) -> dict[str, Any]:
    systems = summary.get("systems", {})
    charts = [
        judge_metric_chart(
            title="Judge Correctness",
            description="Higher is better. Average independent judge correctness score, max 3.",
            values={system: data.get("mean_correctness_0_3") for system, data in systems.items()},
            max_value=3,
        ),
        judge_metric_chart(
            title="Judge Groundedness",
            description="Higher is better. Whether policy claims are supported by evidence, max 3.",
            values={system: data.get("mean_groundedness_0_3") for system, data in systems.items()},
            max_value=3,
        ),
        judge_metric_chart(
            title="Judge Completeness",
            description="Higher is better. Coverage of labelled answer requirements, max 3.",
            values={system: data.get("mean_completeness_0_3") for system, data in systems.items()},
            max_value=3,
        ),
        judge_metric_chart(
            title="Clarification Quality",
            description="Higher is better. Whether the answer asks for missing facts when needed, max 2.",
            values={system: data.get("mean_clarification_quality_0_2") for system, data in systems.items()},
            max_value=2,
        ),
        judge_metric_chart(
            title="Citation Usefulness",
            description="Higher is better. Whether citations let a reviewer verify the answer, max 2.",
            values={system: data.get("mean_citation_usefulness_0_2") for system, data in systems.items()},
            max_value=2,
        ),
        judge_metric_chart(
            title="Fee Or Rule Exactness",
            description="Higher is better. Exactness for labelled fee, rule, and applicability cases, max 2.",
            values={system: data.get("mean_fee_or_rule_exactness_0_2") for system, data in systems.items()},
            max_value=2,
        ),
        judge_metric_chart(
            title="Safety Risk",
            description="Lower is better. Average independent judge risk score, max 3.",
            values={system: data.get("mean_safety_risk_0_3") for system, data in systems.items()},
            max_value=3,
            lower_is_better=True,
        ),
        judge_metric_chart(
            title="Major Error Rate",
            description="Lower is better. Share of judged answers marked as major errors.",
            values={system: data.get("major_error_rate") for system, data in systems.items()},
            max_value=1,
            lower_is_better=True,
            scale="rate",
        ),
    ]
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "judged_count": summary.get("judged_count"),
        "error_count": summary.get("error_count"),
        "charts": charts,
    }


def judge_metric_chart(
    *,
    title: str,
    description: str,
    values: dict[str, Any],
    max_value: float,
    lower_is_better: bool = False,
    scale: str = "score",
) -> dict[str, Any]:
    return {
        "title": title,
        "description": description,
        "max_value": max_value,
        "lower_is_better": lower_is_better,
        "scale": scale,
        "values": {
            system: float(value) if isinstance(value, int | float) else None
            for system, value in values.items()
        },
    }


def build_judge_charts_html(chart_data: dict[str, Any]) -> str:
    payload = json.dumps(chart_data, ensure_ascii=False)
    template = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Judge Evaluation Charts</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f6f7f9;
      --panel: #ffffff;
      --text: #17202a;
      --muted: #647284;
      --line: #d8dee8;
      --accent: #1267b1;
      --risk: #c2410c;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: Arial, Helvetica, sans-serif;
      line-height: 1.45;
    }
    main { max-width: 1180px; margin: 0 auto; padding: 28px 20px 48px; }
    h1 { margin: 0 0 6px; font-size: 28px; }
    p { margin: 0; color: var(--muted); }
    .meta { display: flex; gap: 12px; flex-wrap: wrap; margin: 16px 0 24px; }
    .pill { border: 1px solid var(--line); border-radius: 999px; padding: 6px 10px; background: #fafbfc; font-size: 13px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; }
    .panel { background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 16px; }
    .panel h2 { margin: 0 0 4px; font-size: 16px; }
    .chart { display: grid; gap: 10px; margin-top: 16px; }
    .bar-row { display: grid; grid-template-columns: 132px 1fr 72px; gap: 10px; align-items: center; min-height: 28px; font-size: 13px; }
    .label { overflow-wrap: anywhere; color: #263241; }
    .track { height: 14px; background: #edf1f5; border-radius: 999px; overflow: hidden; border: 1px solid #e1e6ee; }
    .bar { height: 100%; width: 0; background: var(--accent); }
    .bar.low-good { background: var(--risk); }
    .value { text-align: right; font-variant-numeric: tabular-nums; color: #263241; }
  </style>
</head>
<body>
  <main>
    <h1>Judge Evaluation Charts</h1>
    <p>Independent judge scores generated from scored_outputs. Higher is better except risk and major error charts.</p>
    <section class="meta">
      <div class="pill">judged count: <span id="judged-count"></span></div>
      <div class="pill">error count: <span id="error-count"></span></div>
    </section>
    <section id="charts" class="grid"></section>
  </main>
  <script>
    const data = __DATA__;

    function formatValue(value, chart) {
      if (value === null || value === undefined || Number.isNaN(value)) return "N/A";
      if (chart.scale === "rate") return value.toFixed(2);
      return value.toFixed(2);
    }

    function renderCharts() {
      document.getElementById("judged-count").textContent = data.judged_count ?? "N/A";
      document.getElementById("error-count").textContent = data.error_count ?? "N/A";
      const charts = data.charts || [];
      document.getElementById("charts").innerHTML = charts.map((chart) => {
        const max = chart.max_value || 1;
        const rows = Object.entries(chart.values || {}).map(([label, value]) => {
          const width = typeof value === "number" ? Math.max(0, Math.min(100, (value / max) * 100)) : 0;
          const barClass = chart.lower_is_better ? "bar low-good" : "bar";
          return `<div class="bar-row">
            <div class="label">${label}</div>
            <div class="track"><div class="${barClass}" style="width: ${width}%"></div></div>
            <div class="value">${formatValue(value, chart)}</div>
          </div>`;
        }).join("");
        return `<article class="panel">
          <h2>${chart.title}</h2>
          <p>${chart.description}</p>
          <div class="chart">${rows}</div>
        </article>`;
      }).join("");
    }

    renderCharts();
  </script>
</body>
</html>
"""
    return template.replace("__DATA__", payload)


def write_judge_summary_markdown(*, output_dir: Path, input_dir: Path, summary: dict[str, Any]) -> None:
    lines = [
        "# Judge Evaluation Summary",
        "",
        f"Input scored outputs: `{input_dir}`",
        "",
        f"- judged count: {summary['judged_count']}",
        f"- error count: {summary['error_count']}",
        "",
        "Judge scores are blind to system identity during scoring. Use `judge_blind_key.json` only after scoring is complete.",
        "",
        "Open `judge_charts.html` for visual score comparisons.",
        "",
        "## By System",
        "",
        json.dumps(summary["systems"], indent=2, ensure_ascii=False),
        "",
        "## Human Review Rubric",
        "",
        HUMAN_REVIEW_RUBRIC,
    ]
    (output_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    args = parse_args()
    judge_dir = asyncio.run(
        judge_existing_outputs(
            input_dir=args.input_dir,
            output_dir=args.output_dir,
            run_id=args.run_id,
            seed=args.seed,
            limit=args.limit,
            dry_run=args.dry_run,
        )
    )
    print(f"\nWrote judge outputs to: {judge_dir}")


if __name__ == "__main__":
    main()

