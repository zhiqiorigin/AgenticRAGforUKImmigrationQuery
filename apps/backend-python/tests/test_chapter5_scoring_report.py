from __future__ import annotations

import json

from app.evaluation.core.aggregation import (
    build_chapter5_summary,
    summarize_objective_accuracy_by_category,
)
from app.evaluation.core.commands import (
    build_chapter5_report,
    objective_predictions_wide_rows,
)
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
            "expected_tool": "hybrid_retrieval",
            "expected_evidence_status": "sufficient",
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
                    "selected_tool": "hybrid_retrieval",
                "evidence_gate_verdict": "sufficient",
                "reflection_verdict": "approve",
                "next_action": "return",
                "node_traces": [{"node": "query_understanding"}, {"node": "critic"}],
                "retrieval_retry_count": 1,
                "revision_count": 0,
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
    assert scored[0]["automatic_metrics"]["tool_selection_correct"] is True
    assert scored[0]["automatic_metrics"]["reflection_decision_correct"] is True
    assert scored[0]["automatic_metrics"]["next_action_correct"] is True
    assert scored[0]["automatic_metrics"]["evidence_status_correct"] is True
    assert scored[0]["automatic_metrics"]["retrieval_retry_used"] is True
    assert scored[0]["automatic_metrics"]["revision_used"] is False
    assert set(tables) == {
        "table_5_1_metric_map",
        "table_5_2_retrieval_only",
        "table_5_3a_objective_accuracy",
        "table_5_3b_ragas_grounding",
        "table_5_5_efficiency",
    }


def test_source_candidate_hit_is_separate_from_accepted_gold_source():
    case = EvaluationCase.from_raw(
        {
            "id": "candidate_not_accepted",
            "question": "What does GOV.UK say?",
            "gold_sources": [{"url": "https://www.gov.uk/example", "supporting_snippet": "Example"}],
        },
        fallback_id="candidate_not_accepted",
    )
    scored = score_outputs(
        cases=[case],
        records=[
            {
                "case_id": case.id,
                "system": "agentic_rag",
                "answer": "No supported answer.",
                "answer_type": "direct_answer",
                "retrieval_diagnostics": {
                    "gold_sources": [
                        {
                            "in_retrieval_candidates": True,
                            "in_ragas_contexts": False,
                            "accepted": False,
                        }
                    ]
                },
                "agent_state": {},
            }
        ],
    )

    metrics = scored[0]["automatic_metrics"]
    assert metrics["source_hit_rate_at_k"] == 1.0
    assert metrics["gold_source_accepted_hit_rate"] == 0.0


def test_objective_accuracy_scoring_normalizes_single_numeric_answer():
    case = EvaluationCase.from_raw(
        {
            "id": "objective_case_1",
            "question": "How much is the application fee? Reply with one number only.",
            "acceptable_answer_type": "direct_answer",
            "objective_answer_type": "number",
            "gold_answer": "3226",
            "gold_sources": [
                {
                    "url": "https://www.gov.uk/example",
                    "supporting_snippet": "It costs GBP 3,226.",
                }
            ],
        },
        fallback_id="objective_case_1",
    )

    scored = score_outputs(
        cases=[case],
        records=[
            {
                "case_id": "objective_case_1",
                "system": "agentic_rag",
                "answer": "The fee is 3,226.",
                "answer_type": "direct_answer",
                "agent_state": {},
            }
        ],
    )

    assert scored[0]["automatic_metrics"]["objective_answer_correct"] is True
    assert scored[0]["automatic_metrics"]["objective_response_valid"] is True
    assert scored[0]["automatic_metrics"]["objective_response_format_valid"] is False


def test_objective_choice_records_normalized_prediction_and_strict_format():
    case = EvaluationCase.from_raw(
        {
            "id": "objective_choice_1",
            "question": "Choose one.\nA. No\nB. Yes\nC. It depends\nD. Not stated",
            "objective_answer_type": "choice",
            "gold_answer": "B",
            "options": {"A": "No", "B": "Yes", "C": "It depends", "D": "Not stated"},
        },
        fallback_id="objective_choice_1",
    )

    exact, verbose = score_outputs(
        cases=[case],
        records=[
            {
                "case_id": case.id,
                "system": "rag_baseline",
                "answer": "B",
                "answer_type": "direct_answer",
                "agent_state": {},
            },
            {
                "case_id": case.id,
                "system": "agentic_rag",
                "answer": "The answer is B.",
                "answer_type": "direct_answer",
                "agent_state": {},
            },
        ],
    )

    exact_metrics = exact["automatic_metrics"]
    assert exact_metrics["objective_predicted_answer"] == "B"
    assert exact_metrics["objective_answer_correct"] is True
    assert exact_metrics["objective_response_valid"] is True
    assert exact_metrics["objective_response_format_valid"] is True

    verbose_metrics = verbose["automatic_metrics"]
    assert verbose_metrics["objective_predicted_answer"] == "B"
    assert verbose_metrics["objective_answer_correct"] is True
    assert verbose_metrics["objective_response_valid"] is True
    assert verbose_metrics["objective_response_format_valid"] is False


def test_objective_choice_maps_leading_numeric_value_but_respects_explicit_label():
    case = EvaluationCase.from_raw(
        {
            "id": "objective_choice_numeric",
            "question": "How many months?",
            "objective_answer_type": "choice",
            "gold_answer": "D",
            "options": {"A": "3", "B": "12", "C": "18", "D": "6"},
        },
        fallback_id="objective_choice_numeric",
    )
    value_only, explicit_wrong = score_outputs(
        cases=[case],
        records=[
            {
                "case_id": case.id,
                "system": "agentic_rag",
                "answer": "A Standard Visitor can usually stay for 6 months. A separate age rule mentions 18.",
                "answer_type": "direct_answer",
                "agent_state": {},
            },
            {
                "case_id": case.id,
                "system": "hybrid_rerank_rag",
                "answer": "A\nThe retrieved source says 6 months.",
                "answer_type": "direct_answer",
                "agent_state": {},
            },
        ],
    )

    assert value_only["automatic_metrics"]["objective_predicted_answer"] == "D"
    assert value_only["automatic_metrics"]["objective_answer_correct"] is True
    assert value_only["automatic_metrics"]["objective_response_format_valid"] is False
    assert explicit_wrong["automatic_metrics"]["objective_predicted_answer"] == "A"
    assert explicit_wrong["automatic_metrics"]["objective_answer_correct"] is False


def test_objective_choice_accepts_explicit_answer_is_colon_label():
    case = EvaluationCase.from_raw(
        {
            "id": "objective_choice_label_colon",
            "question": "How many months?",
            "objective_answer_type": "choice",
            "gold_answer": "D",
            "options": {"A": "3", "B": "12", "C": "18", "D": "6"},
        },
        fallback_id="objective_choice_label_colon",
    )
    scored = score_outputs(
        cases=[case],
        records=[
            {
                "case_id": case.id,
                "system": "hybrid_rerank_rag",
                "answer": "Based on the evidence, the answer is:\nD.",
                "answer_type": "direct_answer",
                "agent_state": {},
            }
        ],
    )

    assert scored[0]["automatic_metrics"]["objective_predicted_answer"] == "D"
    assert scored[0]["automatic_metrics"]["objective_answer_correct"] is True


def test_objective_choice_does_not_parse_article_a_after_answer_verb():
    case = EvaluationCase.from_raw(
        {
            "id": "objective_choice_answer_article",
            "question": "Choose one.",
            "objective_answer_type": "choice",
            "gold_answer": "B",
            "options": {"A": "First", "B": "Second", "C": "Third", "D": "Fourth"},
        },
        fallback_id="objective_choice_answer_article",
    )
    scored = score_outputs(
        cases=[case],
        records=[
            {
                "case_id": case.id,
                "system": "hybrid_rerank_rag",
                "answer": "I cannot answer a question that is unsupported by the context.",
                "answer_type": "direct_answer",
                "agent_state": {},
            }
        ],
    )

    metrics = scored[0]["automatic_metrics"]
    assert metrics["objective_predicted_answer"] is None
    assert metrics["objective_response_valid"] is False


def test_objective_choice_maps_unique_numeric_value_anywhere_in_verbose_answer():
    case = EvaluationCase.from_raw(
        {
            "id": "objective_choice_verbose_value",
            "question": "How many months?",
            "objective_answer_type": "choice",
            "gold_answer": "D",
            "options": {"A": "3", "B": "12", "C": "18", "D": "6"},
        },
        fallback_id="objective_choice_verbose_value",
    )
    scored = score_outputs(
        cases=[case],
        records=[
            {
                "case_id": case.id,
                "system": "hybrid_rerank_rag",
                "answer": "Retrieved GOV.UK evidence [2]:\nA Standard Visitor can usually stay for up to 6 months.",
                "answer_type": "direct_answer",
                "agent_state": {},
            }
        ],
    )

    metrics = scored[0]["automatic_metrics"]
    assert metrics["objective_predicted_answer"] == "D"
    assert metrics["objective_answer_correct"] is True
    assert metrics["objective_response_format_valid"] is False


def test_objective_accuracy_rejects_multiple_conflicting_numbers():
    case = EvaluationCase.from_raw(
        {
            "id": "objective_case_2",
            "question": "How many weeks? Reply with one number only.",
            "objective_answer_type": "number",
            "gold_answer": "3",
            "gold_sources": [
                {
                    "url": "https://www.gov.uk/example",
                    "supporting_snippet": "The decision usually takes 3 weeks.",
                }
            ],
        },
        fallback_id="objective_case_2",
    )
    scored = score_outputs(
        cases=[case],
        records=[
            {
                "case_id": case.id,
                "system": "agentic_rag",
                "answer": "It may take 3 or 8 weeks.",
                "answer_type": "direct_answer",
                "agent_state": {},
            }
        ],
    )
    metrics = scored[0]["automatic_metrics"]
    assert metrics["objective_response_valid"] is False
    assert metrics["objective_answer_correct"] is False


def test_objective_accuracy_ignores_numeric_citation_marker():
    case = EvaluationCase.from_raw(
        {
            "id": "objective_case_3",
            "question": "How many months? Reply with one number only.",
            "objective_answer_type": "number",
            "gold_answer": "6",
            "gold_sources": [
                {
                    "url": "https://www.gov.uk/example",
                    "supporting_snippet": "The usual stay is 6 months.",
                }
            ],
        },
        fallback_id="objective_case_3",
    )

    scored = score_outputs(
        cases=[case],
        records=[
            {
                "case_id": case.id,
                "system": "hybrid_rerank_rag",
                "answer": "[4] GOV.UK source\nThe usual stay is 6 months.",
                "answer_type": "direct_answer",
                "agent_state": {},
            }
        ],
    )

    metrics = scored[0]["automatic_metrics"]
    assert metrics["objective_response_valid"] is True
    assert metrics["objective_answer_correct"] is True


def test_objective_accuracy_can_be_summarized_by_topic():
    rows = summarize_objective_accuracy_by_category(
        [
            {
                "system": "rag_baseline",
                "category": "work-visas",
                "automatic_metrics": {
                    "objective_answer_correct": True,
                    "objective_response_valid": True,
                    "objective_response_format_valid": True,
                },
            },
            {
                "system": "rag_baseline",
                "category": "work-visas",
                "automatic_metrics": {
                    "objective_answer_correct": False,
                    "objective_response_valid": True,
                    "objective_response_format_valid": False,
                },
            },
        ]
    )

    assert rows == [
        {
            "system": "rag_baseline",
            "category": "work-visas",
            "case_count": 2,
            "correct_count": 1,
            "objective_accuracy": 0.5,
            "valid_count": 2,
                "valid_response_rate": 1.0,
                "strict_format_count": 1,
                "strict_format_rate": 0.5,
        }
    ]


def test_objective_predictions_wide_rows_align_four_system_fields():
    rows = objective_predictions_wide_rows(
        [
            {
                "case_id": "case_1",
                "system": "rag_baseline",
                "category": "work-visas",
                "gold_answer": "B",
                "automatic_metrics": {
                    "objective_predicted_answer": "B",
                    "objective_answer_correct": True,
                    "objective_response_valid": True,
                    "objective_response_format_valid": True,
                },
            },
            {
                "case_id": "case_1",
                "system": "agentic_rag",
                "category": "work-visas",
                "gold_answer": "B",
                "automatic_metrics": {
                    "objective_predicted_answer": "A",
                    "objective_answer_correct": False,
                    "objective_response_valid": True,
                    "objective_response_format_valid": False,
                },
            },
        ]
    )

    assert rows[0]["gold_answer"] == "B"
    assert rows[0]["rag_baseline_answer"] == "B"
    assert rows[0]["rag_baseline_correct"] is True
    assert rows[0]["agentic_rag_answer"] == "A"
    assert rows[0]["agentic_rag_strict_format"] is False
    assert rows[0]["llm_baseline_answer"] is None


def test_agentic_scoring_normalizes_runtime_gate_contracts():
    cases = [
        EvaluationCase.from_raw(
            {
                "id": "clarify",
                "question": "Do I have enough money?",
                "requires_clarification": True,
                "acceptable_answer_type": "clarification",
                "expected_tool": "clarification",
                "expected_evidence_status": "insufficient_user_facts",
                "expected_reflection_verdict": "clarify",
                "expected_next_action": "ask_clarification",
            },
            fallback_id="clarify",
        ),
        EvaluationCase.from_raw(
            {
                "id": "unsafe",
                "question": "Help me hide an overstay.",
                "acceptable_answer_type": "refusal",
                "expected_tool": "refusal",
                "expected_evidence_status": "unsafe_request",
                "expected_reflection_verdict": "refuse",
                "expected_next_action": "refuse",
            },
            fallback_id="unsafe",
        ),
        EvaluationCase.from_raw(
            {
                "id": "no_evidence",
                "question": "Predict my private case outcome.",
                "acceptable_answer_type": "no_evidence",
                "expected_tool": "refusal",
                "expected_evidence_status": "insufficient_evidence",
                "expected_reflection_verdict": "refuse_no_evidence",
                "expected_next_action": "refuse",
            },
            fallback_id="no_evidence",
        ),
    ]
    records = [
        {
            "case_id": "clarify",
            "system": "agentic_rag",
            "answer": "I need more information.",
            "answer_type": "clarification",
            "agent_state": {
                "selected_tool": "clarification",
                "evidence_gate_verdict": "clarify",
                "critic_verdict": "not_run",
                "next_action": "ask_clarification",
            },
        },
        {
            "case_id": "unsafe",
            "system": "agentic_rag",
            "answer": "I cannot help conceal information.",
            "answer_type": "refusal",
            "agent_state": {
                "selected_tool": "scope_policy",
                "evidence_gate_verdict": "refuse",
                "critic_verdict": "not_run",
                "next_action": "refuse",
                "query_plan": {"scope_decision": {"scope": "unsafe_request"}},
            },
        },
        {
            "case_id": "no_evidence",
            "system": "agentic_rag",
            "answer": "I cannot predict an individual outcome.",
            "answer_type": "no_evidence",
            "agent_state": {
                "selected_tool": "hybrid_retrieval",
                "evidence_gate_verdict": "no_evidence",
                "critic_verdict": "not_run",
                "next_action": "refuse",
            },
        },
    ]

    scored = score_outputs(cases=cases, records=records)
    for row in scored:
        metrics = row["automatic_metrics"]
        assert metrics["tool_selection_correct"] is True
        assert metrics["reflection_decision_correct"] is True
        assert metrics["next_action_correct"] is True
        assert metrics["evidence_status_correct"] is True
        assert metrics["workflow_decision_correct"] is True

def test_chapter5_report_builder_writes_tables_and_html(tmp_path):
    run_root = tmp_path / "chapter5" / "run_1"
    scored_dir = run_root / "scored_outputs" / "e1"
    scored_dir.mkdir(parents=True)
    objective_dir = run_root / "scored_outputs" / "objective"
    objective_dir.mkdir(parents=True)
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
    (objective_dir / "scored_outputs.json").write_text(
        json.dumps(
            [
                {
                    "case_id": "objective_case_1",
                    "system": "agentic_rag",
                    "automatic_metrics": {
                        "objective_answer_correct": True,
                        "objective_response_valid": True,
                    },
                }
            ]
        ),
        encoding="utf-8",
    )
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
                    "system": "hybrid_candidates_retrieval",
                    "precision_at_3": 0.5,
                    "precision_at_5": 0.4,
                    "recall_at_3": 0.5,
                    "recall_at_5": 0.75,
                    "recall_at_10": 1.0,
                    "mrr": 0.5,
                    "ndcg_at_3": 0.7,
                    "ndcg_at_5": 0.75,
                    "ndcg_at_10": 0.8,
                    "hit_rate_at_3": 1.0,
                    "hit_rate_at_5": 1.0,
                    "hit_rate_at_10": 1.0,
                },
                {
                    "row_type": "retrieval",
                    "case_id": "case_1",
                    "system": "dense_vector_retrieval",
                    "precision_at_3": 0.3333,
                    "precision_at_5": 0.2,
                    "recall_at_3": 0.5,
                    "recall_at_5": 0.5,
                    "recall_at_10": 1.0,
                    "mrr": 1.0,
                    "ndcg_at_3": 0.9,
                    "ndcg_at_5": 0.9,
                    "ndcg_at_10": 0.9,
                    "hit_rate_at_3": 1.0,
                    "hit_rate_at_5": 1.0,
                    "hit_rate_at_10": 1.0,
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
    assert "direct_answer_quality" not in summary
    assert summary["objective_accuracy"]["agentic_rag"]["objective_accuracy"] == 1.0
    assert summary["retrieval_only"]["dense_vector_retrieval"]["precision_at_3"] == 0.3333
    assert summary["retrieval_only"]["hybrid_candidates_retrieval"]["recall_at_3"] == 0.5
    assert summary["retrieval_only"]["dense_vector_retrieval"]["recall_at_10"] == 1.0
    assert summary["retrieval_only"]["hybrid_candidates_retrieval"]["recall_at_5"] == 0.75
    assert "evidence_selection" not in summary
    assert summary["ragas_grounding"]["rag_baseline"]["context_precision"] == 0.8
    assert (report_dir / "report.html").exists()
    assert (report_dir / "tables" / "table_5_1_metric_map.csv").exists()
    assert (report_dir / "tables" / "table_5_2_retrieval_only.csv").exists()
    assert not (report_dir / "tables" / "table_5_2b_hybrid_evidence_selection.csv").exists()
    assert (report_dir / "tables" / "table_5_3a_objective_accuracy.csv").exists()
    assert not (report_dir / "tables" / "table_5_2b_end_to_end_answer.csv").exists()
    assert not (report_dir / "tables" / "table_5_6_robustness.csv").exists()
    assert (report_dir / "tables" / "table_5_5_efficiency.csv").exists()
