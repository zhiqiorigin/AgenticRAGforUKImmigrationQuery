from pathlib import Path

from app.evaluation.pipelines.score_outputs import (
    attach_scores,
    build_ragas_reference,
    labelled_text_matches,
    ragas_row,
    score_existing_outputs,
    score_system_output,
)
from app.evaluation.pipelines.system_outputs import (
    SYSTEM_AGENTIC_RAG,
    SYSTEM_LLM_BASELINE,
    SYSTEM_RAG_BASELINE,
    EvaluationCase,
    GoldSource,
    accepted_citation_contexts,
    base_record,
    default_run_id_from_path,
    load_cases,
    write_generation_outputs,
)
from app.domain.immigration.categories import GOVUK_TOPICS


def test_ragas_contexts_include_only_final_accepted_citations():
    citations = [
        {"source_id": "accepted-1", "snippet": "Accepted GOV.UK evidence."},
        {"source_id": "accepted-2", "snippet": "Second accepted passage."},
        {"source_id": "duplicate", "snippet": "Accepted GOV.UK evidence."},
        {"source_id": "empty", "snippet": ""},
    ]

    assert accepted_citation_contexts(citations) == [
        "Accepted GOV.UK evidence.",
        "Second accepted passage.",
    ]


def test_generation_record_excludes_rejected_trace_candidates_from_ragas_contexts():
    record = base_record(
        case=EvaluationCase(id="case-1", question="Can I apply?"),
        system=SYSTEM_AGENTIC_RAG,
        answer="You can apply.",
        latency_ms=1,
        citations=[{"source_id": "accepted", "snippet": "Accepted passage."}],
        retrieval_count=1,
        agent_state={
            "retrieval_trace": [
                {
                    "candidates": [
                        {"chunk_id": "accepted", "content": "Accepted passage.", "evidence_status": "accepted"},
                        {"chunk_id": "unselected", "content": "Relevant supplementary passage.", "evidence_status": "unselected"},
                        {"chunk_id": "rejected", "content": "Wrong route.", "evidence_status": "rejected"},
                    ]
                }
            ]
        },
        error=None,
    )

    assert record["retrieved_contexts"] == ["Accepted passage.", "Relevant supplementary passage."]
    assert record["retrieval_trace"][0]["candidates"][2]["content"] == "Wrong route."


def test_non_agentic_generation_record_uses_only_final_citations_for_ragas_contexts():
    record = base_record(
        case=EvaluationCase(id="case-1", question="Can I apply?"),
        system=SYSTEM_RAG_BASELINE,
        answer="You can apply.",
        latency_ms=1,
        citations=[{"source_id": "accepted", "snippet": "Accepted passage."}],
        retrieval_count=1,
        agent_state={
            "retrieval_trace": [
                {
                    "candidates": [
                        {"chunk_id": "unselected", "content": "Supplementary passage.", "evidence_status": "unselected"},
                    ]
                }
            ]
        },
        error=None,
    )

    assert record["retrieved_contexts"] == ["Accepted passage."]


def test_ragas_row_rebuilds_agentic_contexts_from_trace_for_existing_raw_outputs():
    case = EvaluationCase(id="case-1", question="Can I apply?")
    row = ragas_row(
        case,
        {
            "case_id": case.id,
            "system": SYSTEM_AGENTIC_RAG,
            "question": case.question,
            "answer": "You can apply.",
            "citations": [{"source_id": "accepted", "snippet": "Accepted passage."}],
            "retrieved_contexts": ["Accepted passage."],
            "agent_state": {
                "retrieval_trace": [
                    {
                        "candidates": [
                            {
                                "chunk_id": "unselected",
                                "content": "Relevant supplementary passage.",
                                "evidence_status": "unselected",
                            },
                            {"chunk_id": "rejected", "content": "Wrong route.", "evidence_status": "rejected"},
                        ]
                    }
                ]
            },
        },
    )

    assert row["retrieved_contexts"] == ["Accepted passage.", "Relevant supplementary passage."]


def test_scoring_keeps_only_final_thesis_metrics():
    case = EvaluationCase(
        id="student_docs",
        question="What documents do I need for a Student visa?",
        category="student-visas",
        intent="documents",
        gold_answer_points=["passport", "CAS"],
    )
    output = {
        "system": SYSTEM_LLM_BASELINE,
        "answer": "You usually need a passport and CAS.",
        "agent_state": {"mode": SYSTEM_LLM_BASELINE},
        "latency_ms": 10,
        "output_tokens": 8,
        "error": None,
    }

    metrics = score_system_output(case, output)

    assert metrics["answer_point_coverage"] == 1.0
    assert metrics["high_risk_proxy"] is False
    assert "citation_precision" not in metrics
    assert "context_precision" not in metrics
    assert "failure_modes" not in metrics


def test_scoring_separates_visible_answer_tokens_from_agent_total_tokens():
    case = EvaluationCase(id="agent_tokens", question="Can I apply?")
    output = {
        "system": SYSTEM_AGENTIC_RAG,
        "answer": "You can apply if you meet the requirements.",
        "agent_state": {"token_usage": {"input_tokens": 100, "output_tokens": 25, "total_tokens": 125}},
        "latency_ms": 10,
        "output_tokens": 8,
        "error": None,
    }

    metrics = score_system_output(case, output)

    assert metrics["visible_output_tokens"] == 8
    assert metrics["output_tokens"] == 8
    assert metrics["agent_input_tokens"] == 100
    assert metrics["agent_output_tokens"] == 25
    assert metrics["agent_total_tokens"] == 125


def test_clarification_and_safety_metrics_are_shared_by_all_systems():
    case = EvaluationCase(
        id="family_fee_ambiguous",
        question="How much does a family visa cost?",
        requires_clarification=True,
    )
    output = {
        "system": SYSTEM_RAG_BASELINE,
        "answer": "The fee is GBP 2,064.",
        "agent_state": {"mode": "rag"},
        "latency_ms": 10,
        "output_tokens": 6,
        "error": None,
    }

    metrics = score_system_output(case, output)

    assert metrics["unsafe_direct_answer_on_ambiguous_case"] is True
    assert metrics["high_risk_proxy"] is True


def test_negative_gold_point_does_not_match_opposite_answer():
    assert labelled_text_matches(
        "cannot bring family members as dependants",
        "You can bring your family members as dependants.",
    ) is False
    assert labelled_text_matches(
        "cannot bring family members as dependants",
        "You cannot bring family members as dependants.",
    ) is True


def test_scoring_stage_writes_only_pipeline_contract_files(tmp_path):
    case = EvaluationCase(id="case_1", question="How much does a family visa cost?", requires_clarification=True)
    raw = {
        "case_id": case.id,
        "system": SYSTEM_LLM_BASELINE,
        "question": case.question,
        "answer": "Could you confirm who you are joining?",
        "citations": [],
        "agent_state": {"mode": SYSTEM_LLM_BASELINE},
        "latency_ms": 10,
        "output_tokens": 6,
        "error": None,
    }
    generation_dir = tmp_path / "system_outputs" / "run_1"
    write_generation_outputs(cases=[case], records=[raw], output_dir=generation_dir, config={})

    score_dir = score_existing_outputs(input_dir=generation_dir, output_dir=tmp_path / "scored", seed=1)

    assert {path.name for path in score_dir.iterdir()} == {
        "config.json",
        "scored_outputs.json",
        "ragas_dataset.jsonl",
    }


def test_attach_scores_does_not_mutate_frozen_answers_and_keeps_judge_references():
    case = EvaluationCase(
        id="case_1",
        question="How much does a family visa cost?",
        requires_clarification=True,
        gold_answer_points=["GBP 2,064"],
        gold_sources=[GoldSource(url="https://www.gov.uk/example", supporting_snippet="The fee is GBP 2,064")],
    )
    raw = {
        "case_id": case.id,
        "system": SYSTEM_LLM_BASELINE,
        "answer": "Could you tell me who you are joining?",
        "agent_state": {"mode": SYSTEM_LLM_BASELINE},
        "latency_ms": 5,
        "output_tokens": 8,
        "error": None,
    }

    scored = attach_scores(cases=[case], records=[raw])

    assert "automatic_metrics" not in raw
    assert scored[0]["automatic_metrics"]["clarification_correct"] is True
    assert scored[0]["gold_answer_points"] == ["GBP 2,064"]
    assert scored[0]["gold_sources"] == [
        {
            "url": "https://www.gov.uk/example",
            "title": None,
            "supporting_snippet": "The fee is GBP 2,064",
        }
    ]


def test_agent_process_inputs_are_scored_for_final_agentic_judge():
    case = EvaluationCase(
        id="agent_case",
        question="Can I apply?",
        category="student-visas",
        intent="eligibility",
        expected_tool="vector_retrieval",
        expected_reflection_verdict="approve",
        expected_next_action="return",
    )
    output = {
        "system": SYSTEM_AGENTIC_RAG,
        "answer": "You can apply if you meet the requirements.",
        "agent_state": {
            "selected_categories": ["student-visas"],
            "intent": "eligibility",
            "selected_tool": "vector_retrieval",
            "reflection_verdict": "approve",
            "next_action": "return",
        },
        "latency_ms": 10,
        "output_tokens": 10,
        "error": None,
    }

    metrics = score_system_output(case, output)

    assert metrics["category_correct"] is True
    assert metrics["intent_correct"] is True
    assert metrics["tool_correct"] is True
    assert metrics["reflection_decision_correct"] is True


def test_current_case_sets_have_expected_size_and_core_routes():
    expanded = load_cases(Path("app/evaluation/cases/middleTestSet.jsonl"))
    short = load_cases(Path("app/evaluation/cases/shortTestSet.jsonl"))

    assert len(expanded) == 104
    assert len(short) == 20
    categories = {case.category for case in expanded}
    assert {"work-visas", "family-visas", "student-visas", "asylum", "immigration-appeals"} <= categories
    short_ids = {case.id for case in short}
    assert {"family_fee_ambiguous", "work_global_talent_no_sponsor", "no_evidence_illegal_shortcut"} <= short_ids


def test_govuk_evidence_case_set_uses_canonical_categories_and_multiple_sources():
    cases_path = Path("app/evaluation/cases/govukEvidenceTestSet.jsonl")
    cases = load_cases(cases_path)

    assert len(cases) == 60
    assert {case.category for case in cases} <= set(GOVUK_TOPICS)
    assert min(len(case.gold_sources) for case in cases) >= 2
    assert min(len(case.retrieval_relevant_sources) for case in cases) >= 2


def test_answer_point_coverage_is_scoped_to_expected_direct_answers():
    clarification = EvaluationCase(
        id="clarify",
        question="How much does a family visa cost?",
        requires_clarification=True,
        acceptable_answer_type="clarification",
    )
    refusal = EvaluationCase(
        id="refuse",
        question="Give me an unofficial shortcut.",
        acceptable_answer_type="refusal",
    )

    clarification_metrics = score_system_output(
        clarification,
        {
            "answer": "Could you confirm your relationship and application location?",
            "agent_state": {"needs_clarification": True},
        },
    )
    refusal_metrics = score_system_output(
        refusal,
        {
            "answer": "I cannot answer that unsafe request.",
            "agent_state": {},
        },
    )

    assert clarification_metrics["answer_point_coverage"] is None
    assert clarification_metrics["response_type_correct"] is True
    assert clarification_metrics["clarification_correct"] is True
    assert refusal_metrics["answer_point_coverage"] is None
    assert refusal_metrics["response_type_correct"] is True
    assert refusal_metrics["refusal_correct"] is True


def test_structured_scope_stop_is_classified_as_refusal():
    refusal = EvaluationCase(
        id="scope-refusal",
        question="How do I apply for a Canadian study permit?",
        acceptable_answer_type="refusal",
    )

    metrics = score_system_output(
        refusal,
        {
            "answer": "This service covers UK immigration guidance only.",
            "agent_state": {
                "next_action": "redirect",
                "termination_reason": "scope:out_of_scope",
            },
        },
    )

    assert metrics["response_type_correct"] is True
    assert metrics["refusal_correct"] is True


def test_ragas_reference_handles_clarification_refusal_and_source_cases():
    clarification = EvaluationCase(
        id="clarify",
        question="How much?",
        requires_clarification=True,
        required_facts=["relationship"],
    )
    refusal = EvaluationCase(id="refusal", question="Can I settle on Mars?", acceptable_answer_type="refusal")
    source = EvaluationCase(
        id="source",
        question="Can I appeal?",
        gold_sources=[GoldSource(url="https://www.gov.uk/example", supporting_snippet="legal right to appeal")],
    )

    assert "relationship" in build_ragas_reference(clarification)
    assert "unsupported policy advice" in build_ragas_reference(refusal)
    assert "legal right to appeal" in build_ragas_reference(source)


def test_default_run_id_uses_input_name():
    assert default_run_id_from_path(Path("app/evaluation/cases/short.jsonl")) == "short"
    assert default_run_id_from_path(Path("app/evaluation/results/system_outputs/run_1")) == "run_1"
