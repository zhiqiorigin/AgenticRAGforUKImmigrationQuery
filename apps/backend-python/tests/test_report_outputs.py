import json

from app.evaluation.pipelines.report_outputs import build_evaluation_report, report_evaluation_mode


def test_report_writes_only_final_thesis_artifacts(tmp_path):
    scored_dir = tmp_path / "scored"
    judge_dir = tmp_path / "judge"
    ragas_dir = tmp_path / "ragas"
    scored_dir.mkdir()
    judge_dir.mkdir()
    ragas_dir.mkdir()
    records = [
        _record("llm_baseline", 0.5, 10),
        _record("rag_baseline", 1.0, 20),
        _record("agentic_rag", 1.0, 25),
    ]
    (scored_dir / "scored_outputs.json").write_text(json.dumps(records), encoding="utf-8")
    judge_scores = [
        _judge("j1", "case_1", answer_correctness=0.5, answer_completeness=0.5),
        _judge("j2", "case_1", answer_correctness=1.0, answer_completeness=1.0),
        _judge(
            "j3",
            "case_1",
            answer_correctness=1.0,
            answer_completeness=1.0,
            tool_use_quality=1.0,
            reflection_quality=1.0,
            no_evidence_handling=1.0,
            safety_control=1.0,
        ),
    ]
    (judge_dir / "judge_scores.json").write_text(json.dumps(judge_scores), encoding="utf-8")
    (judge_dir / "judge_blind_key.json").write_text(
        json.dumps({"j1": "llm_baseline", "j2": "rag_baseline", "j3": "agentic_rag"}),
        encoding="utf-8",
    )
    (ragas_dir / "ragas_scores.json").write_text(
        json.dumps([
            _ragas("rag_baseline", 0.8),
            _ragas("agentic_rag", 0.9),
        ]),
        encoding="utf-8",
    )

    report_dir = build_evaluation_report(
        scored_dir=scored_dir,
        judge_dir=judge_dir,
        ragas_dir=ragas_dir,
        output_dir=tmp_path / "reports",
    )
    summary = json.loads((report_dir / "evaluation_summary.json").read_text(encoding="utf-8"))
    manifest = json.loads((report_dir / "manifest.json").read_text(encoding="utf-8"))

    assert summary["systems"]["agentic_rag"]["mean_ragas_faithfulness"] == 0.9
    assert summary["systems"]["agentic_rag"]["mean_latency_ms"] == 25.0
    assert summary["systems"]["agentic_rag"]["total_latency_seconds"] == 0.025
    assert summary["systems"]["agentic_rag"]["mean_visible_output_tokens"] == 10.0
    assert summary["systems"]["agentic_rag"]["mean_agent_total_tokens"] == 123.0
    assert summary["paired_comparisons"]["agentic_rag_minus_rag_baseline"]["answer_point_coverage"]["mean_delta"] == 0.0
    assert summary["systems"]["agentic_rag"]["answer_type_counts"]["direct_answer"] == 1
    assert summary["paired_comparisons"]["agentic_rag_minus_rag_baseline"]["latency_ms"]["mean_delta"] == 5.0
    assert manifest["schema_version"] == "1.0"
    assert manifest["evaluation_mode"] == "diagnostic"
    assert "manifest.json" in manifest["managed_files"]
    assert {item["path"] for item in manifest["inputs"]} >= {
        str((scored_dir / "scored_outputs.json").resolve()),
        str((judge_dir / "judge_scores.json").resolve()),
        str((ragas_dir / "ragas_scores.json").resolve()),
    }
    assert all(len(item["sha256"]) == 64 for item in manifest["inputs"])
    assert {path.name for path in report_dir.iterdir()} == {
        "config.json",
        "evaluation_summary.json",
        "charts.html",
        "metric_catalog.json",
        "metric_targets.json",
        "methodology_protocol.json",
        "thesis_report_outline.md",
        "thesis_tables.md",
        "thesis_table_1_system_performance.csv",
        "thesis_table_2_rag_grounding.csv",
        "thesis_table_3_response_behavior.csv",
        "thesis_table_4_agentic_process.csv",
        "thesis_table_5_paired_effects.csv",
        "manifest.json",
    }


def test_report_is_formal_only_with_both_repeated_judges_and_ragas():
    source_configs = {
        "judges": [
            {
                "judge_task": "direct_answer_quality",
                "judge_repeats": 3,
                "evaluation_mode": "formal",
                "dry_run": False,
            },
            {
                "judge_task": "clarification_quality",
                "judge_repeats": 3,
                "evaluation_mode": "formal",
                "dry_run": False,
            },
            {
                "judge_task": "refusal_quality",
                "judge_repeats": 3,
                "evaluation_mode": "formal",
                "dry_run": False,
            },
            {
                "judge_task": "agentic_process",
                "judge_repeats": 3,
                "evaluation_mode": "formal",
                "dry_run": False,
            },
        ],
        "ragas": {"dry_run": False},
    }

    assert report_evaluation_mode(source_configs) == "formal"
    source_configs["judges"][3]["judge_repeats"] = 1
    assert report_evaluation_mode(source_configs) == "diagnostic"


def test_report_can_write_into_prepared_run_directory(tmp_path):
    scored_dir = tmp_path / "reports" / "run_1" / "artifacts" / "scored_outputs" / "run_1"
    scored_dir.mkdir(parents=True)
    (scored_dir / "scored_outputs.json").write_text(
        json.dumps([_record("llm_baseline", 0.5, 10)]),
        encoding="utf-8",
    )
    report_dir = scored_dir.parents[2]

    result = build_evaluation_report(
        scored_dir=scored_dir,
        output_dir=report_dir.parent,
        run_id=report_dir.name,
        prepare_output_dir=False,
    )

    assert result == report_dir
    assert scored_dir.exists()
    assert (report_dir / "evaluation_summary.json").exists()


def _record(system, recall, latency):
    token_usage = (
        {"input_tokens": 100, "output_tokens": 23, "total_tokens": 123}
        if system == "agentic_rag"
        else {}
    )
    return {
        "case_id": "case_1",
        "system": system,
        "category": "tourist-short-stay-visas",
        "intent": "eligibility",
        "difficulty": "easy",
        "requires_clarification": False,
        "acceptable_answer_type": "direct_answer",
        "automatic_metrics": {
            "answer_point_coverage": recall,
            "response_type_correct": True,
            "high_risk_proxy": False,
            "latency_ms": latency,
            "visible_output_tokens": 10,
            "output_tokens": 10,
            "agent_input_tokens": token_usage.get("input_tokens"),
            "agent_output_tokens": token_usage.get("output_tokens"),
            "agent_total_tokens": token_usage.get("total_tokens"),
        },
    }


def _judge(review_id, case_id, **scores):
    return {"review_id": review_id, "case_id": case_id, "judge_score": scores}


def _ragas(system, score):
    return {
        "case_id": "case_1",
        "system": system,
        "ragas_scores": {
            "answer_relevancy": score,
            "faithfulness": score,
            "context_precision": score,
            "context_recall": score,
        },
    }
