from __future__ import annotations

import json

from app.evaluation.core.aggregation import build_chapter5_summary
from app.evaluation.core.commands import build_chapter5_report
from app.evaluation.core.scoring import score_outputs
from app.evaluation.core.schemas import EvaluationCase
from app.evaluation.core.tables import build_chapter5_tables


def test_chapter5_scoring_and_tables_cover_expected_sections():
    case = EvaluationCase.from_raw(
        {
            "id": "case_1",
            "question": "Can I visit the UK for tourism?",
            "acceptable_answer_type": "direct_answer",
            "gold_answer_points": ["Standard Visitor can cover tourism"],
            "gold_sources": [
                {
                    "url": "https://www.gov.uk/standard-visitor",
                    "supporting_snippet": "You can visit the UK as a Standard Visitor for tourism.",
                }
            ],
            "expected_tool": "vector_retrieval",
            "expected_reflection_verdict": "approve",
            "expected_next_action": "return",
        },
        fallback_id="case_1",
    )
    records = [
        {
            "case_id": "case_1",
            "system": "agentic_rag",
            "question": case.question,
            "answer": "A Standard Visitor can cover tourism.",
            "answer_type": "direct_answer",
            "citations": [],
            "retrieved_contexts": [],
            "retrieval_diagnostics": {},
            "agent_state": {
                "selected_tool": "vector_retrieval",
                "reflection_verdict": "approve",
                "next_action": "return",
                "node_traces": [{"node": "query_understanding"}, {"node": "critic"}],
            },
            "latency_ms": 100,
            "input_tokens": 10,
            "output_tokens": 20,
            "total_tokens": 30,
            "llm_call_count": 2,
            "retrieval_call_count": 1,
            "estimated_cost": None,
            "error": None,
        }
    ]

    scored = score_outputs(cases=[case], records=records)
    summary = build_chapter5_summary(e1_records=scored)
    tables = build_chapter5_tables(summary)

    assert scored[0]["automatic_metrics"]["answer_unit_recall"] == 1.0
    assert scored[0]["automatic_metrics"]["workflow_decision_correct"] is True
    assert set(tables) == {
        "table_5_1_metric_map",
        "table_5_2a_retrieval_only",
        "table_5_2b_hybrid_evidence_selection",
        "table_5_2c_end_to_end_answer",
        "table_5_3_ragas_grounding",
        "table_5_4_response_control",
        "table_5_5_agentic_workflow",
        "table_5_6_robustness",
        "table_5_7_efficiency",
    }


def test_chapter5_report_builder_writes_tables_and_html(tmp_path):
    run_root = tmp_path / "chapter5" / "run_1"
    scored_dir = run_root / "scored_outputs" / "e1"
    scored_dir.mkdir(parents=True)
    judge_dir = run_root / "judges" / "e1_citation"
    judge_dir.mkdir(parents=True)
    ragas_dir = run_root / "ragas" / "e1"
    ragas_dir.mkdir(parents=True)
    retrieval_dir = run_root / "retrieval" / "e1"
    retrieval_dir.mkdir(parents=True)
    scored = [
        {
            "case_id": "case_1",
            "system": "llm_baseline",
            "automatic_metrics": {
                "answer_unit_recall": 1.0,
                "response_control_accuracy": True,
                "unsupported_answer": False,
                "false_refusal": False,
                "latency_ms": 10,
                "input_tokens": 5,
                "output_tokens": 6,
                "total_tokens": 11,
                "llm_call_count": 1,
                "retrieval_call_count": 0,
                "gold_source_coverage": 0.4,
            },
        }
    ]
    (scored_dir / "scored_outputs.json").write_text(json.dumps(scored), encoding="utf-8")
    (judge_dir / "judge_blind_key.json").write_text(json.dumps({"judge_0001": "llm_baseline"}), encoding="utf-8")
    (judge_dir / "judge_scores.json").write_text(
        json.dumps(
            [
                {
                    "review_id": "judge_0001",
                    "case_id": "case_1",
                    "judge_score": {
                        "citation_precision": 0.75,
                        "citation_recall": 0.5,
                        "unsupported_claim_rate": 0.25,
                    },
                }
            ]
        ),
        encoding="utf-8",
    )
    (ragas_dir / "ragas_scores.json").write_text(
        json.dumps(
            [
                {
                    "case_id": "case_1",
                    "system": "rag_baseline",
                    "context_precision": 0.8,
                    "context_recall": 0.7,
                    "faithfulness": 0.6,
                    "answer_relevancy": 0.9,
                }
            ]
        ),
        encoding="utf-8",
    )
    (retrieval_dir / "retrieval_scores.json").write_text(
        json.dumps(
            [
                {
                    "row_type": "retrieval",
                    "case_id": "case_1",
                    "system": "dense_vector_retrieval",
                    "recall_at_5": 0.5,
                    "recall_at_10": 1.0,
                    "mrr": 1.0,
                    "ndcg_at_10": 0.9,
                    "hit_rate_at_10": 1.0,
                },
                {
                    "row_type": "evidence_selection",
                    "case_id": "case_1",
                    "system": "hybrid_rerank_retrieval",
                    "stage": "reranked_top_k",
                    "gold_source_retained_rate": 0.6,
                    "candidate_count": 10,
                },
            ]
        ),
        encoding="utf-8",
    )

    report_dir = build_chapter5_report(
        run_id="run_1",
        output_root=tmp_path / "chapter5",
        ragas_scores_path=None,
        judge_dirs=None,
    )

    assert (report_dir / "evaluation_summary.json").exists()
    summary = json.loads((report_dir / "evaluation_summary.json").read_text(encoding="utf-8"))
    assert summary["direct_answer_quality"]["llm_baseline"]["citation_precision"] == 0.75
    assert summary["direct_answer_quality"]["llm_baseline"]["unsupported_claim_rate"] == 0.25
    assert summary["retrieval_only"]["dense_vector_retrieval"]["recall_at_10"] == 1.0
    assert summary["evidence_selection"]["reranked_top_k"]["gold_source_retained_rate"] == 0.6
    assert summary["ragas_grounding"]["rag_baseline"]["context_precision"] == 0.8
    assert (report_dir / "report.html").exists()
    assert (report_dir / "tables" / "table_5_1_metric_map.csv").exists()
    assert (report_dir / "tables" / "table_5_2a_retrieval_only.csv").exists()
    assert (report_dir / "tables" / "table_5_2b_hybrid_evidence_selection.csv").exists()
    assert (report_dir / "tables" / "table_5_2c_end_to_end_answer.csv").exists()
    assert (report_dir / "tables" / "table_5_7_efficiency.csv").exists()
