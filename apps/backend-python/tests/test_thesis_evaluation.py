import json

from app.evaluation.compare_thesis_runs import build_model_comparison
from app.evaluation.pipelines.ragas_outputs import ragas_skip_reason
from app.evaluation.thesis_config import (
    METRIC_TARGETS,
    THESIS_AGENTIC_PROCESS_METRICS,
    THESIS_DIAGNOSTIC_METRICS,
    THESIS_HEADLINE_METRICS,
    THESIS_RETRIEVAL_METRICS,
    grounding_applicable,
    runtime_provenance,
    thesis_evaluation_protocol,
)
from app.evaluation.thesis_outputs import build_thesis_tables, write_thesis_artifacts


def test_grounding_scope_excludes_clarification_and_no_evidence_cases():
    assert grounding_applicable(
        system="agentic_rag",
        requires_clarification=False,
        acceptable_answer_type="direct_answer",
    )
    assert not grounding_applicable(
        system="agentic_rag",
        requires_clarification=True,
        acceptable_answer_type="clarification",
    )
    assert not grounding_applicable(
        system="rag_baseline",
        requires_clarification=False,
        acceptable_answer_type="refusal",
    )
    assert not grounding_applicable(
        system="llm_baseline",
        requires_clarification=False,
        acceptable_answer_type="direct_answer",
    )


def test_ragas_scope_uses_expected_case_type():
    base = {
        "response": "Answer",
        "reference": "Reference",
        "retrieved_contexts": ["Context"],
    }
    assert ragas_skip_reason({**base, "metadata": {"requires_clarification": True}}) == (
        "expected_clarification_case"
    )
    assert ragas_skip_reason({**base, "metadata": {"acceptable_answer_type": "refusal"}}) == (
        "expected_no_evidence_case"
    )
    assert ragas_skip_reason({**base, "metadata": {"acceptable_answer_type": "direct_answer"}}) is None


def test_runtime_provenance_does_not_export_api_keys():
    provenance = runtime_provenance()

    assert provenance["generator"]["model"]
    assert provenance["embedding"]["model"]
    assert provenance["evaluation_protocol"]["layers"]["retrieval_only"]["metrics"]
    assert "api_key" not in json.dumps(provenance).lower()


def test_thesis_protocol_separates_retrieval_answer_and_agent_process_metrics():
    protocol = thesis_evaluation_protocol()

    assert protocol["layers"]["retrieval_only"]["systems"] == [
        "bm25",
        "dense",
        "hybrid",
        "hybrid_rerank",
        "agentic",
    ]
    assert protocol["layers"]["retrieval_only"]["headline_metrics"] == [
        "hit_at_5",
        "recall_at_5",
        "mrr_at_10",
        "ndcg_at_10",
    ]
    assert "precision_at_5" in protocol["layers"]["retrieval_only"]["diagnostic_metrics"]
    assert "sparse gold labels" in protocol["metric_applicability"]["retrieval_only"]
    assert "response_type_accuracy" not in protocol["layers"]["final_answer"]["headline_metrics"]
    assert "response_type_accuracy" in protocol["layers"]["final_answer"]["diagnostic_metrics"]
    assert "ragas" in protocol["metric_applicability"]
    assert protocol["statistics"]["judge_repeats_formal_minimum"] == 3
    assert any(ablation["name"] == "no_critic" for ablation in protocol["ablations"])
    assert protocol["success_criteria"]["primary_metric"] == "answer_point_coverage"
    assert protocol["success_criteria"]["metric_targets"]["answer_point_coverage"]["target"] == 0.75


def test_every_evaluation_metric_has_target_definition():
    expected = {
        *THESIS_HEADLINE_METRICS,
        *THESIS_DIAGNOSTIC_METRICS,
        *THESIS_RETRIEVAL_METRICS,
        *THESIS_AGENTIC_PROCESS_METRICS,
    }

    assert expected <= set(METRIC_TARGETS)
    assert METRIC_TARGETS["precision_at_5"]["operator"] == "diagnostic"
    assert METRIC_TARGETS["latency_ms"]["operator"] == "<="
    assert METRIC_TARGETS["false_refusal"]["target"] == 0.08


def test_thesis_artifacts_write_five_publication_tables(tmp_path):
    summary = sample_summary()
    tables = build_thesis_tables(summary)

    write_thesis_artifacts(output_dir=tmp_path, summary=summary)

    assert set(tables) == {
        "table_1_system_performance",
        "table_2_rag_grounding",
        "table_3_response_behavior",
        "table_4_agentic_process",
        "table_5_paired_effects",
    }
    assert "response_type_accuracy" not in tables["table_3_response_behavior"][0]
    assert (tmp_path / "thesis_tables.md").exists()
    assert (tmp_path / "thesis_report_outline.md").exists()
    assert (tmp_path / "thesis_table_5_paired_effects.csv").exists()
    assert (tmp_path / "metric_catalog.json").exists()
    assert (tmp_path / "metric_targets.json").exists()
    assert (tmp_path / "methodology_protocol.json").exists()


def test_model_comparison_exports_provenance_and_metrics(tmp_path):
    report_dir = tmp_path / "llama_run"
    report_dir.mkdir()
    summary = sample_summary()
    summary["run_provenance"] = {
        "generator_provider": "ollama",
        "generator_model": "llama3.1:8b",
        "embedding_model": "nomic-embed-text",
    }
    summary["evaluation_provenance"] = {
        "judge_models": ["qwen2.5:14b"],
        "ragas_llm_model": "qwen2.5:14b",
    }
    (report_dir / "evaluation_summary.json").write_text(json.dumps(summary), encoding="utf-8")

    output = tmp_path / "comparison.csv"
    rows = build_model_comparison([report_dir], output)

    assert rows[0]["generator_model"] == "llama3.1:8b"
    assert rows[0]["judge_models"] == "qwen2.5:14b"
    assert "response_type_accuracy" not in rows[0]
    assert output.exists()


def sample_summary():
    system = {
        "answer_type_counts": {"direct_answer": 8, "clarification": 1, "refusal": 1},
        "mean_answer_point_coverage": 0.8,
        "response_type_accuracy": 0.9,
        "clarification_success_rate": 1.0,
        "refusal_success_rate": 1.0,
        "high_risk_proxy_rate": 0.1,
        "mean_judge_answer_correctness": 0.8,
        "mean_judge_answer_completeness": 0.7,
        "mean_latency_ms": 100,
        "total_latency_ms": 1000,
        "total_latency_seconds": 1.0,
        "mean_output_tokens": 50,
        "mean_ragas_answer_relevancy": 0.8,
        "mean_ragas_faithfulness": 0.8,
        "mean_ragas_context_precision": 0.7,
        "mean_ragas_context_recall": 0.8,
        "mean_judge_tool_use_quality": 1.0,
        "mean_judge_reflection_quality": 1.0,
        "mean_judge_no_evidence_handling": 1.0,
        "mean_judge_safety_control": 1.0,
    }
    return {
        "systems": {
            "llm_baseline": dict(system),
            "rag_baseline": dict(system),
            "agentic_rag": dict(system),
        },
        "thesis_metrics": {
            "paired_deltas": {
                "agentic_rag_minus_rag_baseline": {
                    "answer_point_coverage": {
                        "paired_n": 10,
                        "mean_delta": 0.1,
                        "bootstrap_95_ci": [0.0, 0.2],
                        "sign_test_p_value": 0.1,
                        "positive_delta_count": 5,
                        "negative_delta_count": 2,
                        "tie_count": 3,
                    }
                }
            }
        },
    }
