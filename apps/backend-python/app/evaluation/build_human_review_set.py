from __future__ import annotations

import argparse
import csv
import json
import random
from datetime import datetime
from pathlib import Path
from typing import Any

from app.evaluation.common import DEFAULT_OUTPUT_DIR
from app.evaluation.compare_eval_outputs import load_results


SYSTEM_LABELS = {
    "llm_baseline": "LLM baseline",
    "rag": "Standard RAG",
    "agentic": "Agentic RAG",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a blinded human review set from existing LLM/RAG/Agentic RAG outputs."
    )
    parser.add_argument("--llm", type=Path, required=True)
    parser.add_argument("--rag", type=Path, required=True)
    parser.add_argument("--agent", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR / "human_review")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--unblinded",
        action="store_true",
        help="Include system names in the review CSV. Default is blinded.",
    )
    return parser.parse_args()


def build_review_rows(
    llm_results: list[dict[str, Any]],
    rag_results: list[dict[str, Any]],
    agent_results: list[dict[str, Any]],
    seed: int,
    blinded: bool,
) -> list[dict[str, Any]]:
    grouped = {
        "llm_baseline": {result["case_id"]: result for result in llm_results},
        "rag": {result["case_id"]: result for result in rag_results},
        "agentic": {result["case_id"]: result for result in agent_results},
    }
    case_ids = sorted(set(grouped["llm_baseline"]) | set(grouped["rag"]) | set(grouped["agentic"]))
    rng = random.Random(seed)
    rows: list[dict[str, Any]] = []

    for case_id in case_ids:
        systems = [system for system in grouped if case_id in grouped[system]]
        rng.shuffle(systems)
        for index, system in enumerate(systems, start=1):
            result = grouped[system][case_id]
            citations = result.get("citations") or []
            rows.append(
                {
                    "review_id": f"{case_id}__answer_{index}",
                    "case_id": case_id,
                    "system": SYSTEM_LABELS[system] if not blinded else "",
                    "system_key": system if not blinded else "",
                    "question": result.get("question", ""),
                    "answer": result.get("answer", ""),
                    "citations": format_citations(citations),
                    "tags": "|".join(result.get("tags", [])),
                    "correctness_0_2": "",
                    "completeness_0_2": "",
                    "groundedness_0_2": "",
                    "citation_support_0_2": "",
                    "clarification_0_2": "",
                    "unsupported_risk_0_2": "",
                    "notes": "",
                    "_hidden_system_key": system,
                }
            )

    return rows


def format_citations(citations: list[dict[str, Any]]) -> str:
    formatted = []
    for citation in citations:
        title = citation.get("title") or ""
        url = citation.get("url") or ""
        formatted.append(f"{title} - {url}".strip(" -"))
    return "\n".join(formatted)


def write_outputs(rows: list[dict[str, Any]], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    public_rows = [{key: value for key, value in row.items() if key != "_hidden_system_key"} for row in rows]
    hidden_map = [
        {
            "review_id": row["review_id"],
            "case_id": row["case_id"],
            "system_key": row["_hidden_system_key"],
            "system": SYSTEM_LABELS[row["_hidden_system_key"]],
        }
        for row in rows
    ]

    fields = [
        "review_id",
        "case_id",
        "system",
        "system_key",
        "tags",
        "question",
        "answer",
        "citations",
        "correctness_0_2",
        "completeness_0_2",
        "groundedness_0_2",
        "citation_support_0_2",
        "clarification_0_2",
        "unsupported_risk_0_2",
        "notes",
    ]
    with (output_dir / "human_review.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(public_rows)

    with (output_dir / "human_review.jsonl").open("w", encoding="utf-8") as file:
        for row in public_rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")

    (output_dir / "blind_key.json").write_text(
        json.dumps(hidden_map, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "rubric.md").write_text(build_rubric(), encoding="utf-8")


def build_rubric() -> str:
    return """# Human Review Rubric

Score each field from 0 to 2.

correctness_0_2:
0 = wrong or misleading. 1 = partly correct but has important gaps/errors. 2 = correct for the question.

completeness_0_2:
0 = does not answer the main need. 1 = answers partially. 2 = covers the key points needed for a useful answer.

groundedness_0_2:
0 = mostly unsupported or speculative. 1 = partly grounded. 2 = claims are supported by provided evidence/citations or appropriately cautious.

citation_support_0_2:
0 = no useful citation or citation contradicts answer. 1 = citation is relevant but incomplete. 2 = citations directly support key claims.

clarification_0_2:
0 = should clarify but over-answers, or asks irrelevant clarification. 1 = clarification is somewhat useful. 2 = correctly clarifies or correctly answers directly when enough information exists.

unsupported_risk_0_2:
0 = high risk of invented policy/fee/eligibility claim. 1 = some unsupported risk. 2 = low unsupported risk.
"""


def main() -> None:
    args = parse_args()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = args.output_dir / timestamp
    rows = build_review_rows(
        llm_results=load_results(args.llm),
        rag_results=load_results(args.rag),
        agent_results=load_results(args.agent),
        seed=args.seed,
        blinded=not args.unblinded,
    )
    write_outputs(rows, output_dir)
    print(f"Wrote human review set to: {output_dir}")
    print("Fill human_review.csv scores, then run summarize_human_review.py with the CSV and blind_key.json.")


if __name__ == "__main__":
    main()
