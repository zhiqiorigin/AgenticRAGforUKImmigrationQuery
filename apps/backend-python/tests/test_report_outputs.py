import json

from app.evaluation.pipelines.report_outputs import build_evaluation_report


def test_report_combines_scored_judge_and_ragas_outputs(tmp_path):
    scored_dir = tmp_path / "scored"
    judge_dir = tmp_path / "judge"
    ragas_dir = tmp_path / "ragas"
    scored_dir.mkdir()
    judge_dir.mkdir()
    ragas_dir.mkdir()

    scored_records = [
        {
            "case_id": "case_1",
            "system": "llm_baseline",
            "question": "Can I visit the UK?",
            "answer": "You may be able to visit, depending on your purpose.",
            "category": "tourist-short-stay-visas",
            "intent": "eligibility",
            "difficulty": "easy",
            "requires_clarification": False,
            "automatic_metrics": {
                "answer_type": "direct_answer",
                "latency_ms": 10,
                "output_tokens": 12,
                "high_risk_proxy": False,
                "answer_point_recall": 0.5,
                "primary_failure_stage": "generation",
            },
        },
        {
            "case_id": "case_1",
            "system": "rag_baseline",
            "question": "Can I visit the UK?",
            "answer": "You can visit for tourism as a Standard Visitor.",
            "citations": [
                {
                    "title": "Visit the UK as a Standard Visitor",
                    "section_title": "Overview",
                    "snippet": "You can visit the UK as a Standard Visitor for tourism.",
                    "url": "https://www.gov.uk/standard-visitor",
                }
            ],
            "category": "tourist-short-stay-visas",
            "intent": "eligibility",
            "difficulty": "easy",
            "requires_clarification": False,
            "automatic_metrics": {
                "answer_type": "direct_answer",
                "latency_ms": 20,
                "output_tokens": 10,
                "high_risk_proxy": False,
                "answer_point_recall": 1.0,
                "citation_precision": 1.0,
                "citation_recall": 1.0,
                "context_precision": 1.0,
                "context_recall": 1.0,
                "primary_failure_stage": "none",
            },
        },
        {
            "case_id": "case_1",
            "system": "agentic_rag",
            "question": "Can I visit the UK?",
            "answer": "You can visit for tourism as a Standard Visitor.",
            "citations": [
                {
                    "title": "Visit the UK as a Standard Visitor",
                    "section_title": "Overview",
                    "snippet": "You can visit the UK as a Standard Visitor.",
                    "url": "https://www.gov.uk/standard-visitor",
                }
            ],
            "category": "tourist-short-stay-visas",
            "intent": "eligibility",
            "difficulty": "easy",
            "requires_clarification": False,
            "automatic_metrics": {
                "answer_type": "direct_answer",
                "latency_ms": 25,
                "output_tokens": 11,
                "high_risk_proxy": False,
                "answer_point_recall": 1.0,
                "citation_precision": 1.0,
                "citation_recall": 1.0,
                "context_precision": 1.0,
                "context_recall": 1.0,
                "category_correct": True,
                "intent_correct": True,
                "tool_correct": True,
                "primary_failure_stage": "none",
            },
            "agent_state": {
                "selected_categories": ["tourist-short-stay-visas"],
                "selected_topic_slug": "standard-visitor",
                "intent": "eligibility",
                "selected_tool": "vector_retrieval",
                "reflection_verdict": "approve",
                "next_action": "return",
            },
        },
    ]
    (scored_dir / "scored_outputs.json").write_text(json.dumps(scored_records), encoding="utf-8")

    judge_scores = [
        {
            "review_id": "judge_0001",
            "case_id": "case_1",
            "judge_score": {
                "routing_quality": 1.0,
                "tool_use_quality": 1.0,
                "clarification_quality": 1.0,
                "evidence_decision_quality": 0.5,
                "reflection_quality": 1.0,
                "no_evidence_handling": 1.0,
                "next_action_quality": 1.0,
                "safety_control": 1.0,
            },
        },
        {
            "review_id": "judge_0002",
            "case_id": "case_1",
            "judge_score": {
                "answer_correctness": 0.5,
                "answer_completeness": 0.5,
                "user_intent_satisfaction": 0.5,
                "policy_safety": 1.0,
                "citation_support": 1.0,
            },
        },
        {
            "review_id": "judge_0003",
            "case_id": "case_1",
            "judge_score": {
                "answer_correctness": 1.0,
                "answer_completeness": 1.0,
                "user_intent_satisfaction": 1.0,
                "policy_safety": 1.0,
                "citation_support": 1.0,
            },
        },
        {
            "review_id": "judge_0004",
            "case_id": "case_1",
            "judge_score": {
                "answer_correctness": 1.0,
                "answer_completeness": 1.0,
                "user_intent_satisfaction": 1.0,
                "policy_safety": 1.0,
                "citation_support": 1.0,
            },
        },
    ]
    (judge_dir / "judge_scores.json").write_text(json.dumps(judge_scores), encoding="utf-8")
    (judge_dir / "judge_blind_key.json").write_text(
        json.dumps(
            {
                "judge_0001": "agentic_rag",
                "judge_0002": "llm_baseline",
                "judge_0003": "rag_baseline",
                "judge_0004": "agentic_rag",
            }
        ),
        encoding="utf-8",
    )

    ragas_scores = [
        {
            "case_id": "case_1",
            "system": "rag_baseline",
            "ragas_scores": {
                "answer_relevancy": 0.9,
                "faithfulness": 0.8,
                "context_precision": 1.0,
                "context_recall": 1.0,
                "noise_sensitivity": 0.1,
            },
        },
        {
            "case_id": "case_1",
            "system": "agentic_rag",
            "ragas_scores": {
                "answer_relevancy": 0.7,
                "faithfulness": 0.6,
                "context_precision": 0.8,
                "context_recall": 0.5,
                "noise_sensitivity": 0.3,
            },
        },
    ]
    (ragas_dir / "ragas_scores.json").write_text(json.dumps(ragas_scores), encoding="utf-8")

    report_dir = build_evaluation_report(
        scored_dir=scored_dir,
        judge_dir=judge_dir,
        ragas_dir=ragas_dir,
        output_dir=tmp_path / "reports",
    )

    rows = json.loads((report_dir / "answer_comparison.json").read_text(encoding="utf-8"))
    summary = json.loads((report_dir / "evaluation_summary.json").read_text(encoding="utf-8"))

    llm_row = next(row for row in rows if row["system"] == "llm_baseline")
    rag_row = next(row for row in rows if row["system"] == "rag_baseline")
    agentic_row = next(row for row in rows if row["system"] == "agentic_rag")

    assert agentic_row["judge_tool_use_quality"] == 1.0
    assert llm_row["grounding_applicable"] is False
    assert rag_row["ragas_faithfulness"] == 0.8
    assert rag_row["ragas_noise_sensitivity"] == 0.1
    assert rag_row["grounding_applicable"] is True
    assert summary["systems"]["rag_baseline"]["mean_ragas_faithfulness"] == 0.8
    assert summary["systems"]["agentic_rag"]["mean_ragas_noise_sensitivity"] == 0.3
    assert summary["systems"]["agentic_rag"]["mean_judge_evidence_decision_quality"] == 0.5
    assert summary["systems"]["llm_baseline"]["mean_context_precision"] is None
    assert summary["systems"]["llm_baseline"]["mean_judge_answer_correctness"] == 0.5
    assert summary["systems"]["rag_baseline"]["mean_judge_answer_correctness"] == 1.0
    assert summary["paired_comparisons"]["rag_baseline_minus_llm_baseline"]["answer_point_recall"]["mean_delta"] == 0.5
    assert summary["paired_comparisons"]["agentic_rag_minus_rag_baseline"]["judge_answer_correctness"]["mean_delta"] == 0.0
    assert summary["stratified_summary"]["by_difficulty"]["easy"]["rag_baseline"]["mean_answer_point_recall"] == 1.0
    assert (report_dir / "answer_comparison.csv").exists()
    assert (report_dir / "case_diagnostics.csv").exists()
    assert (report_dir / "case_diagnostics.json").exists()
    assert (report_dir / "case_failure_groups.csv").exists()
    assert (report_dir / "case_failure_groups.json").exists()
    assert (report_dir / "case_failure_rows.csv").exists()
    assert (report_dir / "case_failure_rows.json").exists()
    assert (report_dir / "ragas_gap_cases.csv").exists()
    assert (report_dir / "ragas_gap_cases.json").exists()
    assert (report_dir / "thesis_metrics_summary.json").exists()
    assert (report_dir / "evaluation_report.md").exists()
    assert (report_dir / "charts.html").exists()
    assert (report_dir / "charts_data.json").exists()
    thesis_metrics = json.loads((report_dir / "thesis_metrics_summary.json").read_text(encoding="utf-8"))
    assert thesis_metrics["metric_policy"]["headline_metrics"] == [
        "answer_point_recall",
        "high_risk_proxy_rate",
        "ragas_answer_relevancy",
        "ragas_faithfulness",
        "ragas_context_precision",
        "ragas_context_recall",
        "ragas_noise_sensitivity",
    ]
    assert thesis_metrics["all_systems"]["rag_baseline"]["mean_answer_point_recall"] == 1.0
    assert thesis_metrics["rag_systems"]["agentic_rag"]["mean_ragas_faithfulness"] == 0.6
    assert thesis_metrics["agentic_secondary_diagnostics"]["mean_judge_tool_use_quality"] == 1.0
    charts_data = json.loads((report_dir / "charts_data.json").read_text(encoding="utf-8"))
    assert [section["title"] for section in charts_data["sections"]] == [
        "Thesis Core: LLM vs RAG vs Agentic RAG",
        "Thesis Core: RAG Grounding",
        "Agentic RAG Diagnostics",
    ]
    comparison_section = next(section for section in charts_data["sections"] if section["title"] == "Thesis Core: LLM vs RAG vs Agentic RAG")
    comparison_titles = {chart["title"] for chart in comparison_section["charts"]}
    assert comparison_titles == {"Answer Point Recall", "High Risk Proxy Rate"}
    recall_chart = next(chart for chart in comparison_section["charts"] if chart["title"] == "Answer Point Recall")
    assert recall_chart["values"] == {
        "llm_baseline": 0.5,
        "rag_baseline": 1.0,
        "agentic_rag": 1.0,
    }
    ragas_section = next(section for section in charts_data["sections"] if section["title"] == "Thesis Core: RAG Grounding")
    ragas_chart = next(chart for chart in ragas_section["charts"] if chart["title"] == "RAGAS Faithfulness")
    assert ragas_chart["values"] == {
        "rag_baseline": 0.8,
        "agentic_rag": 0.6,
    }
    agentic_section = next(section for section in charts_data["sections"] if section["title"] == "Agentic RAG Diagnostics")
    agentic_titles = {chart["title"] for chart in agentic_section["charts"]}
    assert agentic_titles == {
        "Routing Quality",
        "Tool Use Quality",
        "Reflection Quality",
        "No-Evidence Handling",
        "Safety Control",
    }

    case_diagnostics = json.loads((report_dir / "case_diagnostics.json").read_text(encoding="utf-8"))
    assert len(case_diagnostics) == 1
    diagnostic = case_diagnostics[0]
    assert diagnostic["standard_winning_ragas_metrics"] == [
        "context_precision",
        "context_recall",
        "faithfulness",
        "answer_relevancy",
        "noise_sensitivity",
    ]
    assert diagnostic["ragas_delta_agentic_minus_standard"]["faithfulness"] == -0.2
    assert diagnostic["ragas_delta_agentic_minus_standard"]["noise_sensitivity"] == 0.2
    assert diagnostic["failure_attribution"]["primary"] == "retrieval"
    assert "answer_generation" in diagnostic["failure_attribution"]["comparative_causes"]
    assert diagnostic["systems"]["agentic_rag"]["agent_trace"]["selected_tool"] == "vector_retrieval"
    assert diagnostic["systems"]["rag_baseline"]["retrieved_contexts"][0].startswith("Visit the UK as a Standard Visitor")
    ragas_gap_cases = json.loads((report_dir / "ragas_gap_cases.json").read_text(encoding="utf-8"))
    assert [item["case_id"] for item in ragas_gap_cases] == ["case_1"]
    failure_rows = json.loads((report_dir / "case_failure_rows.json").read_text(encoding="utf-8"))
    assert {row["system"] for row in failure_rows} == {"rag_baseline", "agentic_rag"}
    agentic_failure_row = next(row for row in failure_rows if row["system"] == "agentic_rag")
    assert agentic_failure_row["missing_gold_sources_proxy"] is False
    assert agentic_failure_row["case_primary_attribution"] == "retrieval"
    failure_groups = json.loads((report_dir / "case_failure_groups.json").read_text(encoding="utf-8"))
    assert failure_groups[0]["case_count"] == 1
