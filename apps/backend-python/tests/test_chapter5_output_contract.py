from __future__ import annotations

from app.evaluation.core.outputs import normalize_frozen_output, validate_frozen_output
from app.evaluation.core.schemas import FROZEN_OUTPUT_FIELDS
from app.evaluation.core.systems import (
    EvaluationCase as SystemEvaluationCase,
    SYSTEM_HYBRID_RERANK_RAG,
    SYSTEM_RAG_BASELINE,
    base_record,
    build_llm_prompt,
    llm_baseline_generation_system_prompt,
    llm_baseline_system_prompt,
    objective_output_instruction,
    objective_output_contract,
    rag_generation_system_prompt,
    with_objective_output_contract,
)
from app.core.rag.prompts import RAG_BASIC_SYSTEM_PROMPT, RAG_SYSTEM_PROMPT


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
    assert objective_output_contract(case) == {
        "version": "objective_single_value_v1",
        "answer_type": "choice",
        "valid_outputs": ["A", "B"],
        "strict": True,
    }


def test_non_objective_case_keeps_original_system_prompt():
    case = SystemEvaluationCase.from_raw(
        {"id": "general_1", "question": "Can I visit the UK?"},
        fallback_id="general_1",
    )

    assert objective_output_instruction(case) is None
    assert with_objective_output_contract("BASE", case) == "BASE"


def test_objective_llm_baseline_requires_a_best_choice_without_refusal_conflict():
    case = SystemEvaluationCase.from_raw(
        {
            "id": "objective_llm_prompt",
            "question": "Choose one.\nA. First\nB. Second",
            "objective_answer_type": "choice",
            "gold_answer": "B",
            "options": {"A": "First", "B": "Second"},
        },
        fallback_id="objective_llm_prompt",
    )

    system_prompt = llm_baseline_system_prompt(case)
    user_prompt = build_llm_prompt(case)

    assert "must choose the single best answer" in system_prompt
    assert "Do not ask questions" in system_prompt
    assert "Return exactly one uppercase option label: A, B, C, or D" in system_prompt
    assert "If you are unsure, say so clearly" not in system_prompt
    assert user_prompt == case.question
    assert "Ask for missing facts" not in user_prompt
    assert "Objective-answer evaluation output contract" not in llm_baseline_generation_system_prompt(case)


def test_non_objective_llm_baseline_preserves_uncertainty_behavior():
    case = SystemEvaluationCase.from_raw(
        {"id": "general_llm_prompt", "question": "Can I visit the UK?"},
        fallback_id="general_llm_prompt",
    )

    assert "ask a clarification question" in llm_baseline_system_prompt(case)
    assert "Ask for missing facts" in build_llm_prompt(case)


def test_objective_rag_comparison_uses_same_generation_prompt():
    case = SystemEvaluationCase.from_raw(
        {
            "id": "objective_prompt_control",
            "question": "Choose one.",
            "objective_answer_type": "choice",
            "gold_answer": "B",
            "options": {"A": "First", "B": "Second"},
        },
        fallback_id="objective_prompt_control",
    )

    assert rag_generation_system_prompt(case=case, system=SYSTEM_RAG_BASELINE) == RAG_BASIC_SYSTEM_PROMPT
    assert rag_generation_system_prompt(case=case, system=SYSTEM_HYBRID_RERANK_RAG) == RAG_BASIC_SYSTEM_PROMPT


def test_non_objective_hybrid_keeps_production_generation_prompt():
    case = SystemEvaluationCase.from_raw(
        {"id": "general_hybrid", "question": "Can I visit the UK?"},
        fallback_id="general_hybrid",
    )

    assert rag_generation_system_prompt(case=case, system=SYSTEM_HYBRID_RERANK_RAG) == RAG_SYSTEM_PROMPT


def test_objective_frozen_answer_is_normalized_without_losing_raw_output():
    case = SystemEvaluationCase.from_raw(
        {
            "id": "objective_3",
            "question": "How many months?",
            "objective_answer_type": "choice",
            "gold_answer": "D",
            "options": {"A": "3", "B": "12", "C": "18", "D": "6"},
        },
        fallback_id="objective_3",
    )

    record = base_record(
        case=case,
        system="agentic_rag",
        answer="A Standard Visitor can usually stay for 6 months.",
        latency_ms=10,
        citations=[],
        retrieval_count=1,
        agent_state={},
        error=None,
    )

    assert record["answer"] == "D"
    assert record["raw_answer"] == "A Standard Visitor can usually stay for 6 months."
    assert record["objective_predicted_answer"] == "D"
    assert record["objective_response_format_valid"] is False
    assert record["objective_normalization_status"] == "normalized"
