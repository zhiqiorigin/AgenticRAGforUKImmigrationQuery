"""Build the four-option O1-MC v1 diagnostic dataset from reviewed O1 v2 facts.

The derived set isolates answer selection from free-form scalar formatting.  It
is intentionally marked development-visible and must not be presented as a new
held-out set because its facts and sources are inherited from O1 v2.
"""

from __future__ import annotations

from collections import Counter
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
SOURCE_PATH = HERE / "govukObjectiveAnswerAccuracySet_v2.jsonl"
OUTPUT_PATH = HERE / "govukObjectiveMultipleChoiceSet_v1.jsonl"
LABELS = ("A", "B", "C", "D")


NUMERIC_DISTRACTORS = {
    "2": ("1", "3", "5"),
    "3": ("1", "6", "12"),
    "4": ("3", "5", "6"),
    "5": ("2", "3", "10"),
    "6": ("3", "12", "18"),
    "7": ("5", "10", "14"),
    "8": ("3", "6", "12"),
    "10": ("6", "12", "20"),
    "12": ("6", "18", "24"),
    "14": ("7", "21", "28"),
    "17": ("16", "18", "21"),
    "18": ("12", "21", "24"),
    "20": ("10", "30", "50"),
    "24": ("12", "18", "36"),
    "28": ("14", "21", "30"),
    "42": ("18", "24", "36"),
    "48": ("24", "72", "96"),
    "72": ("24", "48", "96"),
    "90": ("30", "60", "120"),
    "135": ("115", "150", "234"),
    "200": ("100", "250", "400"),
    "390": ("200", "430", "500"),
    "10000": ("5000", "7500", "15000"),
    "29000": ("25000", "30000", "38700"),
}

BOOLEAN_DISTRACTORS = (
    "It depends",
    "Not stated",
)


def load_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if line.strip()
    ]


def balanced_gold_labels(rows: list[dict]) -> dict[str, str]:
    by_category: dict[str, list[dict]] = {}
    for row in rows:
        by_category.setdefault(str(row["category"]), []).append(row)

    # Each six-case topic contains every label, with two labels repeated.  The
    # six possible repeated-label pairs occur twice across the 12 topics, so
    # global labels remain exactly balanced without a topic-label shortcut.
    repeated_pairs = (
        ("A", "B"), ("A", "C"), ("A", "D"),
        ("B", "C"), ("B", "D"), ("C", "D"),
    ) * 2
    assignments: dict[str, str] = {}
    for category_index, category in enumerate(sorted(by_category)):
        ranked = sorted(
            by_category[category],
            key=lambda row: hashlib.sha256(
                f"o1-mc-v1:{row['id']}".encode("utf-8")
            ).hexdigest(),
        )
        if len(ranked) != 6:
            raise ValueError(f"Expected six cases for {category}, got {len(ranked)}")
        topic_labels = [*LABELS, *repeated_pairs[category_index]]
        for row, label in zip(ranked, topic_labels):
            assignments[row["id"]] = label
    return assignments


def strip_output_contract(question: str) -> str:
    patterns = (
        r"\s*Reply with one number only\.\s*$",
        r"\s*Reply Yes or No only\.\s*$",
        r"\s*Answer Yes or No only\.\s*$",
    )
    cleaned = question.strip()
    for pattern in patterns:
        cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)
    return cleaned.rstrip(" ?") + "?"


def option_values(row: dict) -> list[str]:
    answer_type = row["objective_answer_type"]
    gold = str(row["gold_answer"]).strip()
    if answer_type == "number":
        distractors = NUMERIC_DISTRACTORS.get(gold)
        if distractors is None:
            raise ValueError(f"No reviewed distractors for numeric answer {gold}: {row['id']}")
        values = [gold, *distractors]
        if len({Decimal(value) for value in values}) != 4:
            raise ValueError(f"Numeric options are not unique: {row['id']}")
        return values
    if answer_type == "boolean":
        normalized = "Yes" if gold.lower() in {"yes", "true"} else "No"
        opposite = "No" if normalized == "Yes" else "Yes"
        return [normalized, opposite, *BOOLEAN_DISTRACTORS]
    raise ValueError(f"Unsupported source objective type {answer_type}: {row['id']}")


def build_options(*, values: list[str], gold_label: str) -> dict[str, str]:
    gold_value, *distractors = values
    options: dict[str, str] = {}
    distractor_index = 0
    for label in LABELS:
        if label == gold_label:
            options[label] = gold_value
        else:
            options[label] = distractors[distractor_index]
            distractor_index += 1
    return options


def build_case(row: dict, *, gold_label: str) -> dict:
    options = build_options(values=option_values(row), gold_label=gold_label)
    question = strip_output_contract(str(row["question"]))
    option_block = "\n".join(f"{label}. {options[label]}" for label in LABELS)
    return {
        "id": str(row["id"]).replace("objective_", "objective_mc_", 1),
        "base_case_id": row["id"],
        "question": f"{question}\n\nChoose one option.\n{option_block}",
        "category": row["category"],
        "intent": "objective_multiple_choice",
        "acceptable_answer_type": "direct_answer",
        "objective_answer_type": "choice",
        "gold_answer": gold_label,
        "acceptable_answers": [],
        "options": options,
        "gold_sources": row["gold_sources"],
        "source_accessed_at": row.get("source_accessed_at"),
        "tags": ["multiple-choice", "derived-from-o1-v2", "development-visible"],
        "notes": (
            "O1-MC v1 diagnostic derived from the reviewed O1 v2 fact and source. "
            "It isolates option selection from free-form output formatting and is not a fresh held-out case."
        ),
    }


def build_rows(source_rows: list[dict]) -> list[dict]:
    labels = balanced_gold_labels(source_rows)
    rows = [build_case(row, gold_label=labels[row["id"]]) for row in source_rows]
    validate_rows(rows)
    return rows


def validate_rows(rows: list[dict]) -> None:
    if len(rows) != 72:
        raise ValueError(f"Expected 72 rows, got {len(rows)}")
    category_counts = Counter(row["category"] for row in rows)
    if set(category_counts.values()) != {6}:
        raise ValueError(f"Topic balance changed: {category_counts}")
    label_counts = Counter(row["gold_answer"] for row in rows)
    if label_counts != Counter({label: 18 for label in LABELS}):
        raise ValueError(f"Gold labels are not balanced: {label_counts}")
    for row in rows:
        if set(row["options"]) != set(LABELS):
            raise ValueError(f"Invalid option labels: {row['id']}")
        if len({value.casefold() for value in row["options"].values()}) != 4:
            raise ValueError(f"Duplicate option text: {row['id']}")
        if row["question"].count("Choose one option.") != 1:
            raise ValueError(f"Missing choice instruction: {row['id']}")


def main() -> None:
    rows = build_rows(load_jsonl(SOURCE_PATH))
    OUTPUT_PATH.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(rows)} cases to {OUTPUT_PATH}")
    print(dict(sorted(Counter(row['gold_answer'] for row in rows).items())))


if __name__ == "__main__":
    main()
