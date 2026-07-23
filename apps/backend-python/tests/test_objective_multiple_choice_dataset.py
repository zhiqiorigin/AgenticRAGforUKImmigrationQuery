from collections import Counter
import json

from app.evaluation.cases.build_objective_multiple_choice_v1 import (
    LABELS,
    SOURCE_PATH,
    balanced_gold_labels,
    build_rows,
    load_jsonl,
)
from app.evaluation.cases.build_objective_multiple_choice_v2_150 import (
    ADDITIONAL_FACTS,
    OUTPUT_PATH as OUTPUT_150_PATH,
    assign_additional_labels,
    build_rows as build_150_rows,
    load_evidence_rows,
)
from app.evaluation.core.datasets import DATASET_OBJECTIVE, validate_dataset


def test_o1_mc_builder_is_deterministic_balanced_and_source_preserving():
    source_rows = load_jsonl(SOURCE_PATH)
    first = build_rows(source_rows)
    second = build_rows(source_rows)

    assert first == second
    assert len(first) == 72
    assert Counter(row["gold_answer"] for row in first) == Counter(
        {label: 18 for label in LABELS}
    )
    assert Counter(row["category"] for row in first) == Counter(
        row["category"] for row in source_rows
    )
    for category in {row["category"] for row in first}:
        topic_labels = Counter(
            row["gold_answer"] for row in first if row["category"] == category
        )
        assert set(topic_labels) == set(LABELS)
        assert sorted(topic_labels.values()) == [1, 1, 2, 2]
    assert all(row["objective_answer_type"] == "choice" for row in first)
    assert all(len(row["options"]) == 4 for row in first)
    assert all(row["gold_sources"] == source["gold_sources"] for row, source in zip(first, source_rows))
    assert all("Reply with one number only" not in row["question"] for row in first)
    assert all("Reply Yes or No only" not in row["question"] for row in first)


def test_o1_mc_gold_label_assignment_is_independent_of_source_order():
    source_rows = load_jsonl(SOURCE_PATH)

    assert balanced_gold_labels(source_rows) == balanced_gold_labels(list(reversed(source_rows)))


def test_generated_o1_mc_dataset_passes_objective_schema_validation(tmp_path):
    rows = build_rows(load_jsonl(SOURCE_PATH))
    generated_path = tmp_path / "govukObjectiveMultipleChoiceSet_v1.jsonl"
    generated_path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )
    result = validate_dataset(cases_path=generated_path, dataset_role=DATASET_OBJECTIVE)

    assert result["case_count"] == 72
    assert result["error_count"] == 0


def test_o1_mc_150_builder_is_deterministic_and_preserves_first_72_cases():
    base_rows = build_rows(load_jsonl(SOURCE_PATH))
    evidence_rows = load_evidence_rows()

    first = build_150_rows(base_rows, evidence_rows)
    second = build_150_rows(base_rows, evidence_rows)

    assert first == second
    assert len(ADDITIONAL_FACTS) == 78
    assert len(first) == 150
    assert first[:72] == base_rows
    assert len({row["id"] for row in first}) == 150
    assert len({row["question"] for row in first}) == 150
    assert Counter(row["gold_answer"] for row in first) == Counter(
        {"A": 38, "B": 38, "C": 37, "D": 37}
    )
    assert sorted(Counter(row["category"] for row in first).values()) == [12] * 6 + [13] * 6

    type_labels = {"number": Counter(), "boolean": Counter()}
    for row in first:
        gold_value = row["options"][row["gold_answer"]]
        value_type = "boolean" if gold_value in {"Yes", "No"} else "number"
        type_labels[value_type][row["gold_answer"]] += 1
    assert type_labels["boolean"] == Counter({label: 18 for label in LABELS})
    assert type_labels["number"] == Counter({"A": 20, "B": 20, "C": 19, "D": 19})

    for category in {row["category"] for row in first}:
        labels = Counter(row["gold_answer"] for row in first if row["category"] == category)
        assert max(labels.values()) - min(labels.values()) <= 1
        assert set(labels) == set(LABELS)

    for row in first[72:]:
        assert row["tags"] == [
            "multiple-choice",
            "derived-from-evidence-v3",
            "development-visible",
        ]
        assert len(row["gold_sources"]) == 1
        assert row["gold_sources"][0]["url"].startswith("https://www.gov.uk/")
        assert row["gold_sources"][0]["supporting_snippet"].strip()
        assert row["source_accessed_at"]
        assert set(row["options"]) == set(LABELS)
        assert row["options"][row["gold_answer"]]


def test_o1_mc_150_additional_label_assignment_is_order_independent():
    base_rows = build_rows(load_jsonl(SOURCE_PATH))

    assert assign_additional_labels(base_rows) == assign_additional_labels(list(reversed(base_rows)))


def test_generated_o1_mc_150_dataset_passes_objective_schema_validation():
    result = validate_dataset(cases_path=OUTPUT_150_PATH, dataset_role=DATASET_OBJECTIVE)

    assert result["case_count"] == 150
    assert result["error_count"] == 0

    rows = load_jsonl(OUTPUT_150_PATH)
    assert all("human-reviewed-2026-07-21" in row["tags"] for row in rows)
