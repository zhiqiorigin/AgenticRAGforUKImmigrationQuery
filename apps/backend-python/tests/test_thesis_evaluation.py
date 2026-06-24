import json

from app.evaluation.compare_thesis_runs import build_model_comparison
from app.evaluation.pipelines.ragas_outputs import ragas_skip_reason
from app.evaluation.thesis_config import grounding_applicable, runtime_provenance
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
    assert "api_key" not in json.dumps(provenance).lower()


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
    assert (tmp_path / "thesis_tables.md").exists()
    assert (tmp_path / "thesis_report_outline.md").exists()
    assert (tmp_path / "thesis_table_5_paired_effects.csv").exists()
    assert (tmp_path / "metric_catalog.json").exists()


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
        "mean_judge_routing_quality": 1.0,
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
