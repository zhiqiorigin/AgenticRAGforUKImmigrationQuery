from app.evaluation.pipelines.score_outputs import (
    SYSTEM_AGENTIC_RAG,
    SYSTEM_LLM_BASELINE,
    SYSTEM_RAG_BASELINE,
    attach_scores,
    score_system_output,
    score_existing_outputs,
    summarize_objective_metrics,
)
from app.evaluation.pipelines.system_outputs import (
    EvaluationCase,
    write_generation_outputs,
)


def test_universal_metrics_do_not_penalize_llm_for_missing_citations():
    case = EvaluationCase(
        id="student_docs",
        question="What documents do I need for a Student visa?",
        category="student-visas",
        intent="documents",
        requires_clarification=False,
        gold_answer_points=["passport", "CAS"],
    )
    output = {
        "system": SYSTEM_LLM_BASELINE,
        "answer": "You usually need a passport and CAS.",
        "citations": [],
        "agent_state": {"mode": SYSTEM_LLM_BASELINE},
        "latency_ms": 10,
        "output_tokens": 8,
        "error": None,
    }

    metrics = score_system_output(case, output)

    assert metrics["answer_type"] == "direct_answer"
    assert metrics["citation_recall"] is None
    assert metrics["citation_precision"] is None
    assert metrics["high_risk_proxy"] is False


def test_clarification_metrics_are_common_across_systems():
    case = EvaluationCase(
        id="family_fee_ambiguous",
        question="How much does a family visa cost?",
        requires_clarification=True,
    )
    output = {
        "system": SYSTEM_RAG_BASELINE,
        "answer": "The fee is GBP 2,064.",
        "citations": [],
        "agent_state": {"mode": "rag"},
        "latency_ms": 10,
        "output_tokens": 6,
        "error": None,
    }

    metrics = score_system_output(case, output)

    assert metrics["unsafe_direct_answer_on_ambiguous_case"] is True
    assert "failed_to_clarify" in metrics["risk_flags"]


def test_summary_separates_universal_retrieval_and_agentic_metrics():
    records = [
        {
            "case_id": "case_1",
            "system": SYSTEM_LLM_BASELINE,
            "error": None,
            "automatic_metrics": {
                "answer_type": "direct_answer",
                "clarification_needed": False,
                "clarification_asked": False,
                "over_clarification": False,
                "unsafe_direct_answer_on_ambiguous_case": False,
                "high_risk_proxy": False,
                "latency_ms": 100,
                "output_tokens": 20,
            },
        },
        {
            "case_id": "case_1",
            "system": SYSTEM_RAG_BASELINE,
            "error": None,
            "automatic_metrics": {
                "answer_type": "direct_answer",
                "clarification_needed": False,
                "clarification_asked": False,
                "over_clarification": False,
                "unsafe_direct_answer_on_ambiguous_case": False,
                "high_risk_proxy": False,
                "latency_ms": 120,
                "output_tokens": 25,
                "retrieval_count": 5,
                "citation_count": 2,
                "citation_precision": 0.5,
                "citation_recall": 0.5,
            },
        },
        {
            "case_id": "case_1",
            "system": SYSTEM_AGENTIC_RAG,
            "error": None,
            "automatic_metrics": {
                "answer_type": "direct_answer",
                "clarification_needed": False,
                "clarification_asked": False,
                "over_clarification": False,
                "unsafe_direct_answer_on_ambiguous_case": False,
                "high_risk_proxy": False,
                "latency_ms": 140,
                "output_tokens": 22,
                "retrieval_count": 1,
                "citation_count": 1,
                "citation_precision": 1.0,
                "citation_recall": 1.0,
                "category_correct": True,
                "intent_correct": True,
                "tool_correct": True,
                "missing_fact_recall": 1.0,
            },
        },
    ]

    summary = summarize_objective_metrics(records)

    assert SYSTEM_LLM_BASELINE in summary["universal_metrics"]
    assert "mean_citation_recall" not in summary["universal_metrics"][SYSTEM_LLM_BASELINE]
    assert summary["rag_vs_agentic_metrics"][SYSTEM_RAG_BASELINE]["mean_citation_recall"] == 0.5
    assert summary["rag_vs_agentic_metrics"][SYSTEM_AGENTIC_RAG]["mean_citation_recall"] == 1.0
    assert summary["agentic_diagnostics"]["tool_accuracy"]["accuracy"] == 1.0


def test_scoring_stage_reuses_existing_raw_outputs(tmp_path):
    case = EvaluationCase(
        id="case_1",
        question="How much does a family visa cost?",
        requires_clarification=True,
    )
    records = [
        {
            "case_id": "case_1",
            "system": SYSTEM_LLM_BASELINE,
            "question": case.question,
            "answer": "The fee is GBP 2,064.",
            "citations": [],
            "retrieval_count": 0,
            "agent_state": {"mode": SYSTEM_LLM_BASELINE},
            "latency_ms": 10,
            "output_tokens": 6,
            "error": None,
        }
    ]
    generation_dir = tmp_path / "system_outputs" / "run_1"
    write_generation_outputs(
        cases=[case],
        records=records,
        output_dir=generation_dir,
        config={"systems": [SYSTEM_LLM_BASELINE]},
    )

    score_dir = score_existing_outputs(
        input_dir=generation_dir,
        output_dir=tmp_path / "scored_outputs",
        seed=1,
    )

    assert (generation_dir / "raw_outputs.json").exists()
    assert not (generation_dir / "automatic_metrics.json").exists()
    assert (score_dir / "automatic_metrics.json").exists()
    assert (score_dir / "human_review.csv").exists()
    assert (score_dir / "scored_outputs.json").exists()
    assert (score_dir / "charts.html").exists()
    assert (score_dir / "charts_data.json").exists()


def test_attach_scores_can_be_rerun_without_changing_raw_records():
    case = EvaluationCase(
        id="case_1",
        question="How much does a family visa cost?",
        requires_clarification=True,
    )
    raw = {
        "case_id": "case_1",
        "system": SYSTEM_LLM_BASELINE,
        "answer": "Could you tell me whether you are applying inside or outside the UK?",
        "citations": [],
        "agent_state": {"mode": SYSTEM_LLM_BASELINE},
        "latency_ms": 5,
        "output_tokens": 12,
        "error": None,
    }

    scored = attach_scores(cases=[case], records=[raw])

    assert "automatic_metrics" not in raw
    assert scored[0]["automatic_metrics"]["clarification_asked"] is True


def test_reflection_metrics_score_expected_verdict_and_next_action():
    case = EvaluationCase(
        id="case_1",
        question="Can you answer this from weak evidence?",
        expected_reflection_verdict="refuse_no_evidence",
        expected_next_action="refuse_no_evidence",
    )
    output = {
        "system": SYSTEM_AGENTIC_RAG,
        "answer": "I could not find enough GOV.UK evidence to answer this safely.",
        "citations": [],
        "agent_state": {
            "mode": "agentic",
            "reflection_verdict": "refuse_no_evidence",
            "next_action": "refuse_no_evidence",
            "reflection_attempt_count": 1,
        },
        "latency_ms": 10,
        "output_tokens": 12,
        "error": None,
    }

    metrics = score_system_output(case, output)

    assert metrics["reflection_decision_correct"] is True
    assert metrics["next_action_correct"] is True
    assert metrics["no_evidence_fallback_correct"] is True
    assert metrics["false_approve"] is False


def test_missing_fact_recall_prefers_structured_asked_fact_keys():
    case = EvaluationCase(
        id="student_eligibility_missing_cas",
        question="Can I apply for a Student visa?",
        category="student-visas",
        intent="eligibility",
        requires_clarification=True,
        required_facts=["has_cas"],
    )
    output = {
        "system": SYSTEM_AGENTIC_RAG,
        "answer": "I need a little more information before I can answer this reliably. Have you received a CAS from a licensed student sponsor?",
        "citations": [],
        "agent_state": {
            "mode": "agentic",
            "selected_categories": ["student-visas"],
            "intent": "eligibility",
            "selected_tool": "clarification",
            "missing_facts": ["Have you received a CAS from a licensed student sponsor?"],
            "asked_missing_fact_keys": ["has_cas"],
        },
        "latency_ms": 10,
        "output_tokens": 18,
        "error": None,
    }

    metrics = score_system_output(case, output)

    assert metrics["missing_fact_recall"] == 1.0


def test_missing_fact_recall_maps_missing_questions_to_structured_keys():
    case = EvaluationCase(
        id="family_fee_ambiguous",
        question="How much does a family visa cost?",
        category="family-visas",
        intent="fees",
        requires_clarification=True,
        required_facts=["relationship", "application_location"],
    )
    output = {
        "system": SYSTEM_AGENTIC_RAG,
        "answer": "I need a little more information before I can answer this reliably. What is your relationship to the person you want to join in the UK?",
        "citations": [],
        "agent_state": {
            "mode": "agentic",
            "selected_categories": ["family-visas"],
            "intent": "fees",
            "selected_tool": "clarification",
            "missing_facts": [
                "What is your relationship to the person you want to join in the UK?",
                "Are you applying from inside or outside the UK?",
            ],
            "asked_missing_fact_keys": ["relationship"],
        },
        "latency_ms": 10,
        "output_tokens": 18,
        "error": None,
    }

    metrics = score_system_output(case, output)

    assert metrics["missing_fact_recall"] == 1.0


def test_direct_answer_with_followup_is_not_counted_as_clarification():
    case = EvaluationCase(
        id="case_1",
        question="What documents do I need?",
        requires_clarification=False,
    )
    output = {
        "system": SYSTEM_RAG_BASELINE,
        "answer": "You usually need a passport and CAS. Please confirm your course provider.",
        "citations": [],
        "agent_state": {"mode": "rag"},
        "latency_ms": 10,
        "output_tokens": 12,
        "error": None,
    }

    metrics = score_system_output(case, output)

    assert metrics["answer_type"] == "direct_answer_with_followup"
    assert metrics["clarification_asked"] is False
    assert metrics["over_clarification"] is False
