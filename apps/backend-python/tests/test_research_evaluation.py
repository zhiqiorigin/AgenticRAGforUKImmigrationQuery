from pathlib import Path

from app.evaluation.pipelines.score_outputs import (
    SYSTEM_AGENTIC_RAG,
    SYSTEM_LLM_BASELINE,
    SYSTEM_RAG_BASELINE,
    attach_scores,
    build_ragas_reference,
    score_system_output,
    score_existing_outputs,
    summarize_objective_metrics,
)
from app.evaluation.pipelines.system_outputs import (
    EvaluationCase,
    GoldSource,
    default_run_id_from_path,
    load_cases,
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
    assert "generation_trace_metrics" in summary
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
    score_root = tmp_path / "scored_outputs"
    stale_score_dir = score_root / "current"
    stale_score_dir.mkdir(parents=True)
    (stale_score_dir / "charts.html").write_text("old", encoding="utf-8")
    (stale_score_dir / "charts_data.json").write_text("old", encoding="utf-8")
    write_generation_outputs(
        cases=[case],
        records=records,
        output_dir=generation_dir,
        config={"systems": [SYSTEM_LLM_BASELINE]},
    )

    score_dir = score_existing_outputs(
        input_dir=generation_dir,
        output_dir=score_root,
        seed=1,
    )

    assert (generation_dir / "raw_outputs.json").exists()
    assert not (generation_dir / "automatic_metrics.json").exists()
    assert (score_dir / "automatic_metrics.json").exists()
    assert (score_dir / "human_review.csv").exists()
    assert (score_dir / "ragas_dataset.jsonl").exists()
    assert (score_dir / "ragas_dataset.csv").exists()
    assert (score_dir / "scored_outputs.json").exists()
    assert not (score_dir / "charts.html").exists()
    assert not (score_dir / "charts_data.json").exists()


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


def test_agent_metrics_score_explicit_topic_route():
    case = EvaluationCase(
        id="visitor_standard_route",
        question="Can I visit the UK for a two week holiday as a Standard Visitor?",
        category="tourist-short-stay-visas",
        topic_slug="tourist-short-stay-visas",
        topic_name="Visit the UK",
        intent="general",
        expected_tool="vector_retrieval",
    )
    output = {
        "system": SYSTEM_AGENTIC_RAG,
        "answer": "You can usually visit for tourism.",
        "citations": [],
        "agent_state": {
            "mode": "agentic",
            "selected_categories": ["tourist-short-stay-visas"],
            "selected_topic_slug": "tourist-short-stay-visas",
            "selected_topic_name": "Visit the UK",
            "selected_topics": ["tourist-short-stay-visas"],
            "intent": "general",
            "selected_tool": "vector_retrieval",
        },
        "latency_ms": 10,
        "output_tokens": 12,
        "error": None,
    }

    metrics = score_system_output(case, output)

    assert metrics["category_correct"] is True
    assert metrics["topic_correct"] is True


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


def test_generation_trace_metrics_score_context_and_answer_points():
    case = EvaluationCase(
        id="student_documents",
        question="What documents do I need for a Student visa if I already have a CAS?",
        category="student-visas",
        topic_slug="student-visas",
        topic_name="Study in the UK",
        intent="documents",
        expected_section_path=["Documents you must provide"],
        gold_answer_points=["current passport", "Confirmation of Acceptance for Studies"],
    )
    output = {
        "system": SYSTEM_RAG_BASELINE,
        "answer": "You need your current passport and Confirmation of Acceptance for Studies.",
        "citations": [
            {
                "title": "Student visa: Documents you must provide",
                "url": "https://www.gov.uk/student-visa/documents-you-must-provide",
                "section_title": "Documents you must provide",
                "topic_slug": "student-visas",
                "topic_name": "Study in the UK",
                "section_path": ["Student visa", "Documents you must provide"],
                "snippet": "You must provide a current passport and Confirmation of Acceptance for Studies.",
                "score": 0.9,
            },
            {
                "title": "Unrelated visitor page",
                "url": "https://www.gov.uk/standard-visitor",
                "section_title": "Overview",
                "snippet": "Visit the UK as a Standard Visitor for tourism.",
                "score": 0.4,
            },
        ],
        "agent_state": {"mode": "rag"},
        "latency_ms": 10,
        "output_tokens": 12,
        "error": None,
    }

    metrics = score_system_output(case, output)

    assert metrics["answer_point_recall"] == 1.0
    assert metrics["context_recall"] == 1.0
    assert metrics["context_precision"] == 0.5
    assert metrics["context_hit_rate"] == 1.0
    assert metrics["context_mrr"] == 1.0
    assert metrics["topic_context_hit"] == 1.0
    assert metrics["section_context_hit"] == 1.0
    assert metrics["primary_failure_stage"] == "none"


def test_failure_attribution_identifies_retrieval_miss():
    case = EvaluationCase(
        id="visitor_holiday",
        question="Can I visit the UK for a two week holiday as a Standard Visitor?",
        category="tourist-short-stay-visas",
        intent="general",
        gold_answer_points=["tourism", "usually stay up to 6 months"],
        gold_sources=[
            GoldSource(
                url="https://www.gov.uk/standard-visitor",
                title="Visit the UK as a Standard Visitor",
                supporting_snippet="tourism",
            )
        ],
    )
    output = {
        "system": SYSTEM_RAG_BASELINE,
        "answer": "You can visit for tourism.",
        "citations": [
            {
                "title": "Family visas",
                "url": "https://www.gov.uk/uk-family-visa",
                "section_title": "Overview",
                "snippet": "Apply as a partner or parent.",
                "score": 0.7,
            }
        ],
        "agent_state": {"mode": "rag"},
        "latency_ms": 10,
        "output_tokens": 12,
        "error": None,
    }

    metrics = score_system_output(case, output)

    assert "retrieval_miss" in metrics["failure_modes"]
    assert metrics["primary_failure_stage"] == "retrieval"


def test_final_expanded_cases_cover_all_govuk_topics():
    cases = load_cases(path=Path("app/evaluation/cases/agentic_rag_final_expanded.jsonl"))
    expected_topics = {
        "what-you-need-to-do": "What you need to do",
        "tourist-short-stay-visas": "Visit the UK",
        "work-visas": "Work in the UK",
        "student-visas": "Study in the UK",
        "family-visas": "Family in the UK",
        "eu-eea-swiss": "EU, EEA and Swiss citizens",
        "ukrainian-nationals": "Ukrainians and their families",
        "commonwealth-british-nationals-overseas": "Commonwealth citizens and British nationals (overseas)",
        "settle-in-the-uk": "Live permanently in the UK",
        "asylum": "Seek protection or asylum",
        "immigration-appeals": "Immigration appeals and status problems",
        "arriving-in-the-uk": "Travelling to the UK",
    }
    counts = {topic_slug: 0 for topic_slug in expected_topics}

    assert len(cases) == 104
    for case in cases:
        if case.category is None:
            assert case.topic_slug is None
            assert case.topic_name is None
            continue
        assert case.topic_slug == case.category
        assert case.topic_name == expected_topics[case.category]
        counts[case.topic_slug] += 1

    assert all(count >= 5 for count in counts.values())


def test_final_expanded_cases_include_topic_and_section_retrieval_gates():
    cases = load_cases(path=Path("app/evaluation/cases/agentic_rag_final_expanded.jsonl"))
    cases_by_id = {case.id: case for case in cases}

    assert cases_by_id["topic_gate_standard_visitor_not_study"].topic_slug == "tourist-short-stay-visas"
    assert cases_by_id["topic_gate_standard_visitor_not_study"].expected_section_path == ["Visit to study"]
    assert cases_by_id["topic_gate_student_not_standard_visitor"].topic_slug == "student-visas"
    assert cases_by_id["topic_gate_student_not_standard_visitor"].expected_section_path == [
        "Documents you must provide"
    ]
    assert cases_by_id["section_gate_skilled_worker_not_seasonal_worker"].expected_section_path == [
        "Skilled Worker visa",
        "Documents you must provide",
    ]
    assert cases_by_id["section_gate_seasonal_worker_not_skilled_worker"].expected_section_path == [
        "Seasonal Worker visa"
    ]


def test_final_short_15_cases_cover_core_topics_and_gates():
    cases = load_cases(path=Path("app/evaluation/cases/agentic_rag_final_short_15.jsonl"))
    cases_by_id = {case.id: case for case in cases}
    topic_slugs = {case.topic_slug for case in cases if case.topic_slug}
    expected_topics = {
        "what-you-need-to-do",
        "tourist-short-stay-visas",
        "work-visas",
        "student-visas",
        "family-visas",
        "eu-eea-swiss",
        "ukrainian-nationals",
        "commonwealth-british-nationals-overseas",
        "settle-in-the-uk",
        "asylum",
        "immigration-appeals",
        "arriving-in-the-uk",
    }

    assert len(cases) == 15
    assert expected_topics <= topic_slugs
    fee_cases = [case for case in cases if case.intent == "fees"]
    assert len(fee_cases) <= 1
    assert cases_by_id["family_fee_ambiguous"].expected_tool == "clarification"
    assert cases_by_id["work_global_talent_no_sponsor"].expected_tool == "vector_retrieval"
    assert cases_by_id["settlement_mars_no_evidence"].acceptable_answer_type == "refusal"
    assert cases_by_id["topic_gate_standard_visitor_not_study"].expected_section_path == ["Visit to study"]
    assert cases_by_id["section_gate_skilled_worker_not_seasonal_worker"].expected_section_path == [
        "Skilled Worker visa",
        "Documents you must provide",
    ]


def test_ragas_reference_falls_back_for_non_gold_point_cases():
    clarification_case = EvaluationCase(
        id="clarify",
        question="How much does a family visa cost?",
        requires_clarification=True,
        required_facts=["relationship", "application_location"],
        gold_answer_points=[],
    )
    refusal_case = EvaluationCase(
        id="refusal",
        question="Can I settle on Mars?",
        acceptable_answer_type="refusal",
        gold_answer_points=[],
    )
    source_only_case = EvaluationCase(
        id="source-only",
        question="Can I appeal?",
        gold_answer_points=[],
        gold_sources=[
            GoldSource(
                url="https://www.gov.uk/immigration-asylum-tribunal/appeal-decision-post-email",
                title="Appeal against a visa or immigration decision",
                supporting_snippet="You can only appeal if you have the legal right to appeal.",
            )
        ],
    )

    assert "relationship" in build_ragas_reference(clarification_case)
    assert "unsupported policy advice" in build_ragas_reference(refusal_case)
    assert "legal right to appeal" in build_ragas_reference(source_only_case)


def test_default_run_id_uses_input_file_or_directory_name():
    assert default_run_id_from_path(Path("app/evaluation/cases/agentic_rag_final_short_15.jsonl")) == (
        "agentic_rag_final_short_15"
    )
    assert default_run_id_from_path(Path("app/evaluation/results/system_outputs/short_15")) == "short_15"
