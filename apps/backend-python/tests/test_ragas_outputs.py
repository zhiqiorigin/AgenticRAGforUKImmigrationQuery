import json

from app.evaluation.core.ragas import (
    DEFAULT_RAGAS_METRICS,
    RAGAS_MAX_RETRIES,
    RAGAS_MAX_WORKERS,
    RAGAS_TIMEOUT_SECONDS,
    build_ragas_runtime,
    normalize_score,
    run_ragas_scores,
    split_scorable_ragas_rows,
    summarize_ragas_scores,
)


def test_normalize_score_clamps_to_zero_one():
    assert normalize_score(0.5) == 0.5
    assert normalize_score(2) == 1.0
    assert normalize_score(-1) == 0.0
    assert normalize_score("0.75") == 0.75
    assert normalize_score("N/A") is None
    assert normalize_score(float("nan")) is None


def test_default_ragas_metrics_match_final_thesis_metrics():
    assert DEFAULT_RAGAS_METRICS == [
        "context_precision",
        "context_recall",
        "faithfulness",
        "answer_relevancy",
    ]
    assert RAGAS_TIMEOUT_SECONDS == 180
    assert RAGAS_MAX_RETRIES == 1
    assert RAGAS_MAX_WORKERS == 2


def test_ragas_step_writes_normalized_scores(tmp_path):
    input_dir = tmp_path / "scored"
    input_dir.mkdir()
    row = {
        "case_id": "case_1",
        "system": "agentic_rag",
        "user_input": "Question?",
        "response": "Answer.",
        "retrieved_contexts": ["Context."],
        "reference": "Reference.",
        "reference_contexts": ["Reference context."],
        "metadata": {},
    }
    (input_dir / "ragas_dataset.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    (input_dir / "scored_outputs.json").write_text(
        json.dumps(
            [
                {
                    "case_id": "case_1",
                    "system": "agentic_rag",
                    "automatic_metrics": {
                        "category_correct": True,
                        "intent_correct": True,
                        "tool_correct": True,
                        "reflection_decision_correct": True,
                        "next_action_correct": True,
                    },
                }
            ]
        ),
        encoding="utf-8",
    )

    def fake_evaluator(rows, metrics):
        assert metrics == ["faithfulness"]
        return [
            {
                "case_id": rows[0]["case_id"],
                "system": rows[0]["system"],
                "ragas_scores": {"faithfulness": 1.4},
                "metadata": {},
            }
        ]

    output_dir = run_ragas_scores(
        input_dir=input_dir,
        output_dir=tmp_path / "ragas",
        metrics=["faithfulness"],
        evaluator=fake_evaluator,
    )
    scores = json.loads((output_dir / "ragas_scores.json").read_text(encoding="utf-8"))
    summary = json.loads((output_dir / "ragas_summary.json").read_text(encoding="utf-8"))

    assert scores[0]["ragas_scores"]["faithfulness"] == 1.0
    assert summary["score_scale"] == "0_to_1"
    assert summary["systems"]["agentic_rag"]["mean_faithfulness"] == 1.0
    assert {path.name for path in output_dir.iterdir()} == {
        "config.json",
        "ragas_scores.json",
        "ragas_summary.json",
    }


def test_ragas_step_skips_rows_without_required_fields(tmp_path):
    input_dir = tmp_path / "scored"
    input_dir.mkdir()
    rows = [
        {
            "case_id": "case_1",
            "system": "agentic_rag",
            "user_input": "Question?",
            "response": "Answer.",
            "retrieved_contexts": ["Context."],
            "reference": "Reference.",
            "reference_contexts": ["Reference context."],
            "metadata": {},
        },
        {
            "case_id": "case_2",
            "system": "agentic_rag",
            "user_input": "Question?",
            "response": "Answer.",
            "retrieved_contexts": [],
            "reference": "Reference.",
            "reference_contexts": [],
            "metadata": {},
        },
    ]

    scorable_rows, skipped_scores = split_scorable_ragas_rows(rows, ["faithfulness"])

    assert [row["case_id"] for row in scorable_rows] == ["case_1"]
    assert skipped_scores == [
        {
            "case_id": "case_2",
            "system": "agentic_rag",
            "ragas_scores": {"faithfulness": None},
            "metadata": {
                "ragas_skipped": True,
                "ragas_skip_reason": "missing_retrieved_contexts",
            },
        }
    ]


def test_ragas_step_defaults_to_rag_systems_only(tmp_path):
    input_dir = tmp_path / "scored"
    input_dir.mkdir()
    rows = [
        {
            "case_id": "case_1",
            "system": "llm_baseline",
            "user_input": "Question?",
            "response": "Answer.",
            "retrieved_contexts": [],
            "reference": "Reference.",
            "reference_contexts": [],
            "metadata": {},
        },
        {
            "case_id": "case_1",
            "system": "agentic_rag",
            "user_input": "Question?",
            "response": "Grounded answer.",
            "retrieved_contexts": ["Context."],
            "reference": "Reference.",
            "reference_contexts": ["Reference context."],
            "metadata": {},
        },
        {
            "case_id": "case_1",
            "system": "rag_baseline",
            "user_input": "Question?",
            "response": "Grounded RAG answer.",
            "retrieved_contexts": ["Context."],
            "reference": "Reference.",
            "reference_contexts": ["Reference context."],
            "metadata": {},
        },
        {
            "case_id": "case_1",
            "system": "hybrid_rerank_rag",
            "user_input": "Question?",
            "response": "Grounded hybrid RAG answer.",
            "retrieved_contexts": ["Context."],
            "reference": "Reference.",
            "reference_contexts": ["Reference context."],
            "metadata": {},
        },
    ]
    (input_dir / "ragas_dataset.jsonl").write_text(
        "\n".join(json.dumps(row) for row in rows) + "\n",
        encoding="utf-8",
    )

    def fake_evaluator(rows, metrics):
        assert {row["system"] for row in rows} == {"agentic_rag", "hybrid_rerank_rag", "rag_baseline"}
        return [
            {
                "case_id": row["case_id"],
                "system": row["system"],
                "ragas_scores": {"faithfulness": 1.0},
                "metadata": {},
            }
            for row in rows
        ]

    output_dir = run_ragas_scores(
        input_dir=input_dir,
        output_dir=tmp_path / "ragas",
        metrics=["faithfulness"],
        evaluator=fake_evaluator,
    )
    summary = json.loads((output_dir / "ragas_summary.json").read_text(encoding="utf-8"))

    assert set(summary["systems"]) == {"agentic_rag", "hybrid_rerank_rag", "rag_baseline"}


def test_summarize_ragas_scores_groups_by_system():
    summary = summarize_ragas_scores(
        [
            {"system": "rag_baseline", "ragas_scores": {"faithfulness": 0.5}},
            {"system": "rag_baseline", "ragas_scores": {"faithfulness": 1.0}},
        ]
    )

    assert summary["systems"]["rag_baseline"]["mean_faithfulness"] == 0.75


def test_ragas_runtime_uses_backend_ollama_settings():
    llm, embeddings = build_ragas_runtime()

    assert llm is not None
    assert embeddings is not None
    assert llm.langchain_llm.reasoning is False
