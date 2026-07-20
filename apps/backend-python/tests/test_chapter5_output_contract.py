from __future__ import annotations

from app.evaluation.core.outputs import normalize_frozen_output, validate_frozen_output
from app.evaluation.core.schemas import FROZEN_OUTPUT_FIELDS
from app.evaluation.core.systems import (
    EvaluationCase as SystemEvaluationCase,
    objective_output_instruction,
    with_objective_output_contract,
)


def test_normalize_frozen_output_adds_required_contract_fields():
    record = {
        "case_id": "case_1",
        "system": "rag_baseline",
        "question": "Can I visit the UK?",
        "answer": "You can visit the UK as a Standard Visitor for tourism.",
        "citations": [{"url": "https://www.gov.uk/standard-visitor", "snippet": "tourism"}],
        "retrieved_contexts": ["tourism"],
        "retrieval_count": 3,
        "latency_ms": 120,
        "input_tokens": 20,
        "output_tokens": 15,
        "total_tokens": 35,
    }

    normalized = normalize_frozen_output(record)

    assert all(field in normalized for field in FROZEN_OUTPUT_FIELDS)
    assert normalized["answer_type"] == "direct_answer"
    assert normalized["llm_call_count"] == 1
    assert normalized["retrieval_call_count"] == 1
    assert validate_frozen_output(normalized) == []


def test_llm_baseline_retrieval_call_count_is_zero():
    normalized = normalize_frozen_output(
        {
            "case_id": "case_1",
            "system": "llm_baseline",
            "question": "Can I visit the UK?",
            "answer": "I need more information before answering.",
            "latency_ms": 50,
        }
    )

    assert normalized["retrieval_call_count"] == 0
    assert normalized["llm_call_count"] == 1
    assert validate_frozen_output(normalized) == []


def test_system_dataset_contract_preserves_expected_evidence_status():
    case = SystemEvaluationCase.from_raw(
        {
            "id": "case_1",
            "question": "Do I have enough money?",
            "expected_evidence_status": "insufficient_user_facts",
        },
        fallback_id="case_1",
    )

    assert case.expected_evidence_status == "insufficient_user_facts"
    assert case.to_json()["expected_evidence_status"] == "insufficient_user_facts"


def test_objective_number_contract_requires_one_bare_value_without_gold_leakage():
    case = SystemEvaluationCase.from_raw(
        {
            "id": "objective_1",
            "question": "What is the fee?",
            "objective_answer_type": "number",
            "gold_answer": "135",
        },
        fallback_id="objective_1",
    )

    instruction = objective_output_instruction(case)

    assert instruction is not None
    assert "exactly one numeric value" in instruction
    assert "135" not in instruction
    assert with_objective_output_contract("BASE", case).startswith("BASE\n\n")


def test_objective_choice_contract_exposes_labels_but_not_gold_answer():
    case = SystemEvaluationCase.from_raw(
        {
            "id": "objective_2",
            "question": "Choose one.",
            "objective_answer_type": "choice",
            "gold_answer": "B",
            "options": {"A": "First", "B": "Second"},
        },
        fallback_id="objective_2",
    )

    instruction = objective_output_instruction(case)

    assert instruction is not None
    assert "Valid option labels: A, B" in instruction
    assert "First" not in instruction
    assert "Second" not in instruction


def test_non_objective_case_keeps_original_system_prompt():
    case = SystemEvaluationCase.from_raw(
        {"id": "general_1", "question": "Can I visit the UK?"},
        fallback_id="general_1",
    )

    assert objective_output_instruction(case) is None
    assert with_objective_output_contract("BASE", case) == "BASE"
