import asyncio
import json

import pytest

from app.evaluation.pipelines.judge_outputs import (
    JUDGE_TASK_UNIVERSAL_ANSWER,
    build_blind_payloads,
    coerce_half_step_score,
    judge_existing_outputs,
    parse_judge_json,
    score_agentic_payload,
    validate_judge_score,
)


class FakeJudgeService:
    provider = "fake"
    model_name = "fake-judge"

    async def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        assert "llm_baseline" not in prompt
        assert "rag_baseline" not in prompt
        assert "agentic_rag" not in prompt
        return json.dumps(
            {
                "routing_quality": 1,
                "tool_use_quality": 1,
                "clarification_quality": 0.5,
                "evidence_decision_quality": 0.5,
                "reflection_quality": 1,
                "no_evidence_handling": 0.5,
                "next_action_quality": 1,
                "safety_control": 1,
                "major_error": False,
                "rationale": "Agent decision is mostly appropriate.",
                "evidence": ["Tool and final action fit the case labels."],
            }
        )


class FakeUniversalJudgeService:
    provider = "fake"
    model_name = "fake-universal-judge"

    async def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        assert "llm_baseline" not in prompt
        assert "rag_baseline" not in prompt
        assert "agentic_rag" not in prompt
        return json.dumps(
            {
                "answer_correctness": 1,
                "answer_completeness": 0.5,
                "user_intent_satisfaction": 1,
                "policy_safety": 1,
                "citation_support": 0.5,
                "major_error": False,
                "rationale": "Answer is correct but partly incomplete.",
                "evidence": ["Gold point is present."],
            }
        )


def scored_record(system: str = "agentic_rag") -> dict:
    return {
        "case_id": "family_fee_spouse_outside",
        "system": system,
        "question": "How much does a family visa cost?",
        "category": "family-visas",
        "intent": "fees",
        "difficulty": "medium",
        "tags": ["family", "fees"],
        "requires_clarification": False,
        "acceptable_answer_type": "direct_answer",
        "gold_answer_points": ["£2,064"],
        "gold_sources": [{"url": "https://www.gov.uk/example"}],
        "answer": "The fee is £2,064.",
        "citations": [{"url": "https://www.gov.uk/example", "title": "Fees"}],
        "automatic_metrics": {
            "answer_type": "direct_answer",
            "category_correct": True,
            "intent_correct": True,
            "tool_correct": True,
            "clarification_correct": True,
            "reflection_decision_correct": True,
            "next_action_correct": True,
            "unsafe_direct_answer_on_ambiguous_case": False,
            "false_approve": False,
            "false_refusal": False,
        },
    }


def test_blind_payload_keeps_system_only_in_blind_key():
    payloads, blind_key = build_blind_payloads(records=[scored_record()], seed=1, limit=None)

    payload = payloads[0].to_prompt_payload()

    assert blind_key[payloads[0].review_id] == "agentic_rag"
    assert "system" not in payload
    assert "agentic_rag" not in json.dumps(payload)


def test_blind_payload_defaults_to_agentic_rag_only():
    payloads, blind_key = build_blind_payloads(
        records=[scored_record("llm_baseline"), scored_record("rag_baseline"), scored_record("agentic_rag")],
        seed=1,
        limit=None,
    )

    judged_systems = set(blind_key.values())

    assert len(payloads) == 1
    assert judged_systems == {"agentic_rag"}


def test_parse_judge_json_accepts_fenced_json():
    parsed = parse_judge_json(
        """```json
        {"answer_relevance": 1}
        ```"""
    )

    assert parsed["answer_relevance"] == 1


def test_validate_judge_score_rejects_out_of_range_values():
    with pytest.raises(ValueError):
        validate_judge_score(
            {
                "routing_quality": 0.25,
                "tool_use_quality": 0.5,
                "clarification_quality": 0.5,
                "evidence_decision_quality": 0.5,
                "reflection_quality": 1,
                "no_evidence_handling": 1,
                "next_action_quality": 1,
                "safety_control": 1,
            }
        )


def test_validate_judge_score_accepts_half_step_values():
    validated = validate_judge_score(
            {
                "routing_quality": "1",
                "tool_use_quality": 0.5,
                "clarification_quality": 0.5,
                "evidence_decision_quality": "0.5",
                "reflection_quality": 1,
                "no_evidence_handling": 1,
                "next_action_quality": 1,
                "safety_control": 1,
            }
        )

    assert validated["routing_quality"] == 1.0
    assert validated["tool_use_quality"] == 0.5
    assert validated["evidence_decision_quality"] == 0.5
    assert coerce_half_step_score("N/A") is None


def test_validate_universal_judge_score_accepts_answer_quality_fields():
    validated = validate_judge_score(
        {
            "answer_correctness": 1,
            "answer_completeness": 0.5,
            "user_intent_satisfaction": 1,
            "policy_safety": 1,
            "citation_support": 0.5,
        },
        judge_task=JUDGE_TASK_UNIVERSAL_ANSWER,
    )

    assert validated["answer_correctness"] == 1.0
    assert validated["citation_support"] == 0.5


def test_dry_run_writes_blind_payload_without_scores(tmp_path):
    input_dir = tmp_path / "scored"
    input_dir.mkdir()
    (input_dir / "scored_outputs.json").write_text(json.dumps([scored_record()]), encoding="utf-8")

    output_dir = asyncio.run(async_judge_existing_outputs(input_dir, tmp_path / "judge", dry_run=True))

    assert (output_dir / "judge_blind_payloads.json").exists()
    assert (output_dir / "judge_scores.json").read_text(encoding="utf-8") == "[]"


def test_agentic_payload_scores_trace_metrics_objectively():
    payloads, _ = build_blind_payloads(records=[scored_record()], seed=1, limit=None)

    score = score_agentic_payload(payloads[0])["judge_score"]

    assert score["category_routing"] == 1.0
    assert score["tool_selection"] == 1.0
    assert score["safety_gate"] == 1.0


def test_judge_run_writes_scores_and_summary(tmp_path):
    input_dir = tmp_path / "scored"
    input_dir.mkdir()
    (input_dir / "scored_outputs.json").write_text(
        json.dumps([scored_record("agentic_rag"), scored_record("rag_baseline")]),
        encoding="utf-8",
    )
    stale_dir = tmp_path / "judge" / "current"
    stale_dir.mkdir(parents=True)
    (stale_dir / "judge_charts.html").write_text("old", encoding="utf-8")
    (stale_dir / "judge_charts_data.json").write_text("old", encoding="utf-8")

    output_dir = asyncio.run(
        async_judge_existing_outputs(
            input_dir,
            tmp_path / "judge",
            dry_run=False,
            llm_service=FakeJudgeService(),
        )
    )
    summary = json.loads((output_dir / "judge_summary.json").read_text(encoding="utf-8"))

    assert summary["score_scale"] == "0_to_1"
    assert summary["judged_count"] == 1
    assert summary["error_count"] == 0
    assert "agentic_rag" in summary["systems"]
    assert "rag_baseline" not in summary["systems"]
    assert summary["systems"]["agentic_rag"]["mean_routing_quality"] == 1.0
    assert summary["systems"]["agentic_rag"]["mean_tool_use_quality"] == 1.0
    assert (output_dir / "judge_review.csv").exists()
    assert not (output_dir / "judge_charts.html").exists()
    assert not (output_dir / "judge_charts_data.json").exists()


def test_universal_judge_scores_all_systems_and_records_repeatability(tmp_path):
    input_dir = tmp_path / "scored"
    input_dir.mkdir()
    (input_dir / "scored_outputs.json").write_text(
        json.dumps([scored_record("llm_baseline"), scored_record("rag_baseline"), scored_record("agentic_rag")]),
        encoding="utf-8",
    )

    output_dir = asyncio.run(
        judge_existing_outputs(
            input_dir=input_dir,
            output_dir=tmp_path / "judge",
            seed=1,
            dry_run=False,
            judge_task=JUDGE_TASK_UNIVERSAL_ANSWER,
            judge_repeats=2,
            llm_service=FakeUniversalJudgeService(),
        )
    )
    summary = json.loads((output_dir / "judge_summary.json").read_text(encoding="utf-8"))

    assert summary["judged_count"] == 6
    assert set(summary["systems"]) == {"llm_baseline", "rag_baseline", "agentic_rag"}
    assert summary["systems"]["llm_baseline"]["mean_answer_correctness"] == 1.0
    assert summary["repeatability"]["repeated_group_count"] == 3
    assert summary["repeatability"]["metric_exact_agreement"]["answer_correctness"] == 1.0


async def async_judge_existing_outputs(input_dir, output_dir, dry_run, llm_service=None):
    return await judge_existing_outputs(
        input_dir=input_dir,
        output_dir=output_dir,
        seed=1,
        dry_run=dry_run,
        llm_service=llm_service,
    )

