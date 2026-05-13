from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from app.evaluation.common import DEFAULT_OUTPUT_DIR


SCORE_FIELDS = [
    "correctness_0_2",
    "completeness_0_2",
    "groundedness_0_2",
    "citation_support_0_2",
    "clarification_0_2",
    "unsupported_risk_0_2",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Summarize filled human review scores by system.")
    parser.add_argument("--review-csv", type=Path, required=True)
    parser.add_argument("--blind-key", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR / "human_review_summary")
    return parser.parse_args()


def load_blind_key(path: Path) -> dict[str, dict[str, str]]:
    with path.open("r", encoding="utf-8") as file:
        rows = json.load(file)
    return {row["review_id"]: row for row in rows}


def load_review_rows(path: Path, blind_key: dict[str, dict[str, str]]) -> list[dict[str, Any]]:
    with path.open("r", newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        key = blind_key.get(row["review_id"], {})
        row["system_key"] = row.get("system_key") or key.get("system_key", "")
        row["system"] = row.get("system") or key.get("system", "")
    return rows


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if row.get("system_key"):
            grouped[row["system_key"]].append(row)

    by_system: dict[str, Any] = {}
    for system_key, system_rows in sorted(grouped.items()):
        field_stats = {}
        for field in SCORE_FIELDS:
            scores = [parse_score(row.get(field)) for row in system_rows]
            valid_scores = [score for score in scores if score is not None]
            field_stats[field] = {
                "count": len(valid_scores),
                "mean": round(statistics.mean(valid_scores), 4) if valid_scores else None,
            }
        total_scores = []
        for row in system_rows:
            row_scores = [parse_score(row.get(field)) for field in SCORE_FIELDS]
            valid = [score for score in row_scores if score is not None]
            if len(valid) == len(SCORE_FIELDS):
                total_scores.append(sum(valid))
        by_system[system_key] = {
            "system": system_rows[0].get("system", system_key),
            "reviewed_answers": len(system_rows),
            "complete_scored_answers": len(total_scores),
            "mean_total_0_12": round(statistics.mean(total_scores), 4) if total_scores else None,
            "mean_total_normalized": round(statistics.mean(total_scores) / 12, 4) if total_scores else None,
            "fields": field_stats,
        }

    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "score_fields": SCORE_FIELDS,
        "by_system": by_system,
    }


def parse_score(value: Any) -> float | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        score = float(value)
    except ValueError:
        return None
    if score < 0 or score > 2:
        return None
    return score


def write_outputs(summary: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    with (output_dir / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        fields = ["system_key", "system", "reviewed_answers", "complete_scored_answers", "mean_total_0_12", "mean_total_normalized", *SCORE_FIELDS]
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for system_key, data in summary["by_system"].items():
            row = {
                "system_key": system_key,
                "system": data["system"],
                "reviewed_answers": data["reviewed_answers"],
                "complete_scored_answers": data["complete_scored_answers"],
                "mean_total_0_12": data["mean_total_0_12"],
                "mean_total_normalized": data["mean_total_normalized"],
            }
            for field in SCORE_FIELDS:
                row[field] = data["fields"][field]["mean"]
            writer.writerow(row)


def main() -> None:
    args = parse_args()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = args.output_dir / timestamp
    blind_key = load_blind_key(args.blind_key)
    rows = load_review_rows(args.review_csv, blind_key)
    summary = summarize(rows)
    write_outputs(summary, output_dir)
    print(f"Wrote human review summary to: {output_dir}")


if __name__ == "__main__":
    main()
