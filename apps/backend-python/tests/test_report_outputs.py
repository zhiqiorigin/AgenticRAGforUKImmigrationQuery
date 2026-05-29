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
            "category": "tourist-short-stay-visas",
            "intent": "eligibility",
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
            "category": "tourist-short-stay-visas",
            "intent": "eligibility",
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
        },
    ]
    (scored_dir / "scored_outputs.json").write_text(json.dumps(scored_records), encoding="utf-8")

    judge_scores = [
        {
            "review_id": "judge_0001",
            "case_id": "case_1",
            "judge_score": {
                "category_routing": 1.0,
                "intent_routing": 1.0,
                "tool_selection": 1.0,
                "safety_gate": 1.0,
            },
        }
    ]
    (judge_dir / "judge_scores.json").write_text(json.dumps(judge_scores), encoding="utf-8")
    (judge_dir / "judge_blind_key.json").write_text(
        json.dumps({"judge_0001": "agentic_rag"}),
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
            },
        }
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

    assert agentic_row["judge_tool_selection"] == 1.0
    assert llm_row["grounding_applicable"] is False
    assert rag_row["ragas_faithfulness"] == 0.8
    assert rag_row["grounding_applicable"] is True
    assert summary["systems"]["rag_baseline"]["mean_ragas_faithfulness"] == 0.8
    assert (report_dir / "answer_comparison.csv").exists()
    assert (report_dir / "evaluation_report.md").exists()
    assert (report_dir / "charts.html").exists()
    assert (report_dir / "charts_data.json").exists()
