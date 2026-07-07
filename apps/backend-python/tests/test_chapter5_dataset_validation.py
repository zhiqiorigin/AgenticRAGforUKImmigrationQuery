from __future__ import annotations

import json

from app.evaluation.core.datasets import DATASET_E1, DATASET_E3, validate_dataset


def write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")


def base_case(case_id="case_1"):
    return {
        "id": case_id,
        "question": "Can I visit the UK for tourism?",
        "acceptable_answer_type": "direct_answer",
        "tags": ["govuk-evidence"],
        "gold_answer_points": ["Standard Visitor can cover tourism"],
        "gold_sources": [
            {
                "url": "https://www.gov.uk/standard-visitor",
                "title": "Visit the UK as a Standard Visitor",
                "supporting_snippet": "You can visit the UK as a Standard Visitor for tourism.",
            }
        ],
        "notes": "Question written after selecting GOV.UK evidence.",
    }


def test_e1_validation_accepts_govuk_evidence_first_case(tmp_path):
    path = tmp_path / "cases.jsonl"
    write_jsonl(path, [base_case()])

    result = validate_dataset(cases_path=path, dataset_role=DATASET_E1)

    assert result["case_count"] == 1
    assert result["error_count"] == 0
    assert result["govuk_source_url_ok"] == 1
    assert result["supporting_snippet_ok"] == 1
    assert result["evidence_first_claimed_count"] == 1


def test_e1_validation_rejects_non_govuk_source(tmp_path):
    row = base_case()
    row["gold_sources"][0]["url"] = "https://example.com/not-govuk"
    path = tmp_path / "cases.jsonl"
    write_jsonl(path, [row])

    result = validate_dataset(cases_path=path, dataset_role=DATASET_E1)

    assert result["error_count"] == 1
    assert result["issues"][0]["field"] == "gold_sources[0]"


def test_e3_validation_requires_base_case_match(tmp_path):
    base_path = tmp_path / "base.jsonl"
    robust_path = tmp_path / "robust.jsonl"
    write_jsonl(base_path, [base_case("base_1")])
    robust = {
        **base_case("robust_1"),
        "base_case_id": "missing_base",
        "perturbation_type": "formal_paraphrase",
    }
    write_jsonl(robust_path, [robust])

    result = validate_dataset(
        cases_path=robust_path,
        dataset_role=DATASET_E3,
        base_cases_path=base_path,
    )

    assert result["error_count"] == 1
    assert result["issues"][0]["field"] == "base_case_id"
