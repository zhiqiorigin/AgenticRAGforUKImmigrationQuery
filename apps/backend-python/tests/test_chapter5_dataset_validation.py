from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

from app.evaluation.core.datasets import DATASET_E1, DATASET_E2, DATASET_E3, validate_dataset


REPO_ROOT = Path(__file__).resolve().parents[3]
EVIDENCE_250_PATH = REPO_ROOT / "apps/backend-python/app/evaluation/cases/govukEvidenceTestSet250.jsonl"
EVIDENCE_250_V2_PATH = REPO_ROOT / "apps/backend-python/app/evaluation/cases/govukEvidenceTestSet250_v2.jsonl"
EVIDENCE_250_V3_PATH = REPO_ROOT / "apps/backend-python/app/evaluation/cases/govukEvidenceTestSet250_v3.jsonl"
FEE_ACCURACY_V3_PATH = REPO_ROOT / "apps/backend-python/app/evaluation/cases/govukFeeAccuracyTestSet_v3.jsonl"
EVIDENCE_250_V3_AGENTIC_NO_RETRIEVAL_PATH = (
    REPO_ROOT / "apps/backend-python/app/evaluation/cases/govukEvidenceTestSet250_v3_agentic_no_retrieval.jsonl"
)
GOVUK_TEXT_PATH = REPO_ROOT / "apps/backend-python/data/extraction/text/govuk_pages_text_v2.jsonl"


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


def test_e2_validation_rejects_an_unknown_tool_or_action_label(tmp_path):
    row = {
        "id": "control_1",
        "question": "Can I visit the UK for tourism?",
        "acceptable_answer_type": "direct_answer",
        "expected_tool": "invented_tool",
        "expected_reflection_verdict": "approve",
        "expected_next_action": "return",
        "gold_answer_points": ["Standard Visitor can cover tourism"],
    }
    path = tmp_path / "cases.jsonl"
    write_jsonl(path, [row])

    result = validate_dataset(cases_path=path, dataset_role=DATASET_E2)

    assert result["error_count"] == 1
    assert result["issues"][0]["field"] == "expected_tool"


def test_e1_validation_normalizes_legacy_vector_retrieval_label(tmp_path):
    row = base_case()
    row["expected_tool"] = "vector_retrieval"
    path = tmp_path / "cases.jsonl"
    write_jsonl(path, [row])

    result = validate_dataset(cases_path=path, dataset_role=DATASET_E1)

    assert result["error_count"] == 0


def test_e2_validation_rejects_unknown_reflection_contract_label(tmp_path):
    row = {
        "id": "control_1",
        "question": "Can I visit the UK for tourism?",
        "acceptable_answer_type": "direct_answer",
        "expected_tool": "vector_retrieval",
        "expected_reflection_verdict": "invented_verdict",
        "expected_next_action": "return",
        "gold_answer_points": ["Standard Visitor can cover tourism"],
    }
    path = tmp_path / "cases.jsonl"
    write_jsonl(path, [row])

    result = validate_dataset(cases_path=path, dataset_role=DATASET_E2)

    assert result["error_count"] == 1
    assert result["issues"][0]["field"] == "expected_reflection_verdict"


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


def test_govuk_evidence_250_questions_are_unique_and_late_gold_snippets_are_from_corpus():
    rows = _load_jsonl(EVIDENCE_250_PATH)

    _assert_questions_are_unique(rows)
    _assert_late_gold_snippets_are_from_corpus(rows)


def test_govuk_evidence_250_v2_is_unique_grounded_and_batch_aligned():
    rows = _load_jsonl(EVIDENCE_250_V2_PATH)

    assert len(rows) == 250
    _assert_questions_are_unique(rows)
    _assert_late_gold_snippets_are_from_corpus(rows)
    assert _rows_with_text(rows, "\u923d") == []
    assert _rows_with_text(rows, "\u62e2") == []

    late_intents = Counter(row.get("intent") for row in rows[60:])
    assert late_intents["documents"] <= 100
    assert late_intents["eligibility"] >= 20
    assert late_intents["fees"] >= 15


def test_govuk_evidence_250_v3_has_diverse_multi_evidence_slice():
    rows = _load_jsonl(EVIDENCE_250_V3_PATH)

    assert len(rows) == 213
    _assert_questions_are_unique(rows, expected_count=213)
    assert not any(_is_fee_like_case(row) for row in rows)
    assert _rows_with_text(rows, "\u9225") == []
    assert _rows_with_text(rows, "\u62e2") == []
    assert _rows_with_text(rows, "\u8305") == []

    multi_evidence_rows = [
        row for row in rows if row.get("intent") == "multi_evidence"
    ]
    assert len(multi_evidence_rows) >= 65
    _assert_gold_snippets_are_from_corpus(multi_evidence_rows, require_all_urls=True)
    assert all(
        len({source.get("title", "") for source in row["gold_sources"]}) >= 2
        for row in multi_evidence_rows
    )
    assert sum(
        1
        for row in rows
        if len({source.get("title", "") for source in row["gold_sources"]}) >= 2
    ) >= 65


def test_govuk_evidence_250_v3_and_fee_accuracy_sets_are_separated():
    main_rows = _load_jsonl(EVIDENCE_250_V3_PATH)
    fee_rows = _load_jsonl(FEE_ACCURACY_V3_PATH)

    assert len(fee_rows) > 0
    assert not any(_is_fee_like_case(row) for row in main_rows)
    assert all(_is_fee_like_case(row) for row in fee_rows)
    assert all(len(row["gold_sources"]) == 1 for row in fee_rows)
    assert all("fee-accuracy" in (row.get("tags") or []) for row in fee_rows)
    assert not ({row["id"] for row in main_rows} & {row["id"] for row in fee_rows})
    assert len({_normalize_text(row["question"]) for row in fee_rows}) == len(fee_rows)
    _assert_gold_snippets_are_from_corpus(fee_rows, require_all_urls=True)


def test_govuk_evidence_250_v3_agentic_no_retrieval_slice_is_valid():
    rows = _load_jsonl(EVIDENCE_250_V3_AGENTIC_NO_RETRIEVAL_PATH)

    assert len(rows) > 0
    normalized_questions = [_normalize_text(row["question"]) for row in rows]
    assert len(normalized_questions) == len(set(normalized_questions))
    assert all(
        "agentic-no-retrieval" in (row.get("tags") or [])
        for row in rows
    )
    _assert_gold_snippets_are_from_corpus(rows, require_all_urls=True)


def _load_govuk_text_corpus() -> dict[str, str]:
    corpus_by_url: dict[str, str] = {}
    for line in GOVUK_TEXT_PATH.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        section_text = "\n".join(section.get("text", "") for section in row.get("sections", []))
        page_text = "\n".join([row.get("text", ""), section_text])
        corpus_by_url[row["url"]] = "\n".join(
            [corpus_by_url.get(row["url"], ""), page_text]
        )
    return corpus_by_url


def _normalize_text(value: str) -> str:
    normalized = _clean_mojibake(unicodedata.normalize("NFKC", value or ""))
    return re.sub(r"\s+", " ", normalized).strip().lower()


def _load_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if line.strip()
    ]


def _assert_questions_are_unique(rows: list[dict], *, expected_count: int = 250) -> None:
    normalized_questions = [_normalize_text(row["question"]) for row in rows]
    duplicate_questions = [
        question
        for question, count in Counter(normalized_questions).items()
        if count > 1
    ]

    assert len(rows) == expected_count
    assert duplicate_questions == []


def _assert_late_gold_snippets_are_from_corpus(rows: list[dict]) -> None:
    _assert_gold_snippets_are_from_corpus(rows[60:])


def _assert_gold_snippets_are_from_corpus(
    rows: list[dict], *, require_all_urls: bool = False
) -> None:
    corpus_by_url = _load_govuk_text_corpus()
    missing_snippets = []
    missing_urls = []
    for row in rows:
        for source in row["gold_sources"]:
            page_text = corpus_by_url.get(source["url"], "")
            if not page_text:
                missing_urls.append((row["id"], source["url"]))
                continue
            if _normalize_text(source["supporting_snippet"]) not in _normalize_text(page_text):
                missing_snippets.append((row["id"], source["url"], source["supporting_snippet"]))

    if require_all_urls:
        assert missing_urls == []
    assert missing_snippets == []


def _rows_with_text(rows: list[dict], needle: str) -> list[str]:
    return [
        row["id"]
        for row in rows
        if needle in json.dumps(row, ensure_ascii=False)
    ]


def _is_fee_like_case(row: dict) -> bool:
    question = (row.get("question") or "").lower()
    tags = [str(tag).lower() for tag in row.get("tags") or []]
    return (
        row.get("intent") == "fees"
        or any(tag in {"fees", "fee", "cost", "costs"} for tag in tags)
        or any(term in question for term in ["fee", "fees", "cost", "costs", "how much"])
    )


def _clean_mojibake(value: str) -> str:
    replacements = {
        "\u9225\u6a99e": "’re",
        "\u9225\u6a9de": "’ve",
        "\u9225\u6a92l": "’ll",
        "\u9225\u6a9a": "’s",
        "\u8305": "é",
        "\u62e2": "£",
    }
    for old, new in replacements.items():
        value = value.replace(old, new)
    return value
