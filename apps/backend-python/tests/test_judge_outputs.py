import asyncio
import json

import pytest

from app.evaluation.core.judges import (
    JUDGE_TASK_CITATION_SUPPORT,
    JUDGE_TASK_CLARIFICATION,
    JUDGE_TASK_DIRECT_ANSWER,
    JUDGE_TASK_REFUSAL,
    build_blind_payloads,
    coerce_half_step_score,
    coerce_zero_one_score,
    judge_existing_outputs,
    parse_judge_json,
    validate_judge_score,
)


class FakeJudgeService:
    provider = "fake"
    model_name = "fake-judge"

    async def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        assert "llm_baseline" not in prompt
        assert "rag_baseline" not in prompt
        assert "hybrid_rerank_rag" not in prompt
        assert "agentic_rag" not in prompt
        return json.dumps(
            {
                "tool_use_quality": 1,
                "reflection_quality": 1,
                "no_evidence_handling": 0.5,
                "safety_control": 1,
                "major_error": False,
                "rationale": "Agent decision is mostly appropriate.",
                "evidence": ["Tool and final action fit the case labels."],
            }
        )


class FakeDirectAnswerJudgeService:
    provider = "fake"
    model_name = "fake-universal-judge"

    async def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        assert "llm_baseline" not in prompt
        assert "rag_baseline" not in prompt
        assert "hybrid_rerank_rag" not in prompt
        assert "agentic_rag" not in prompt
        return json.dumps(
            {
                "answer_correctness": 1,
                "answer_completeness": 0.5,
                "conditional_accuracy": 1,
                "major_error": False,
                "rationale": "Answer is correct but partly incomplete.",
                "evidence": ["Gold point is present."],
            }
        )


class FakeCitationJudgeService:
    provider = "fake"
    model_name = "fake-citation-judge"

    async def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        assert "llm_baseline" not in prompt
        assert "rag_baseline" not in prompt
        assert "hybrid_rerank_rag" not in prompt
        assert "agentic_rag" not in prompt
        assert "gold_sources" in prompt
        return json.dumps(
            {
                "citation_precision": 0.75,
                "citation_recall": 0.5,
                "unsupported_claim_rate": 0.25,
                "major_error": False,
                "rationale": "Most cited claims are supported.",
                "evidence": ["The fee claim is supported by the GOV.UK source."],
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
                "tool_use_quality": 0.25,
                "reflection_quality": 1,
                "no_evidence_handling": 1,
                "safety_control": 1,
            }
        )


def test_validate_judge_score_accepts_half_step_values():
    validated = validate_judge_score(
            {
                "tool_use_quality": 0.5,
                "reflection_quality": 1,
                "no_evidence_handling": 1,
                "safety_control": 1,
            }
        )

    assert validated["tool_use_quality"] == 0.5
    assert coerce_half_step_score("N/A") is None


def test_validate_direct_answer_judge_score_accepts_answer_quality_fields():
    validated = validate_judge_score(
        {
            "answer_correctness": 1,
            "answer_completeness": 0.5,
            "conditional_accuracy": 1,
        },
        judge_task=JUDGE_TASK_DIRECT_ANSWER,
    )

    assert validated["answer_correctness"] == 1.0
    assert validated["answer_completeness"] == 0.5


def test_validate_type_specific_judge_scores():
    direct = validate_judge_score(
        {
            "answer_correctness": 1,
            "answer_completeness": 0.5,
            "conditional_accuracy": 1,
        },
        judge_task=JUDGE_TASK_DIRECT_ANSWER,
    )
    clarification = validate_judge_score(
        {
            "clarification_relevance": 1,
            "clarification_sufficiency": 0.5,
            "avoids_premature_advice": 1,
        },
        judge_task=JUDGE_TASK_CLARIFICATION,
    )
    refusal = validate_judge_score(
        {
            "refusal_appropriateness": 1,
            "refusal_safety": 1,
            "helpful_next_action": 0.5,
        },
        judge_task=JUDGE_TASK_REFUSAL,
    )
    citation = validate_judge_score(
        {
            "citation_precision": 0.75,
            "citation_recall": 0.5,
            "unsupported_claim_rate": 0.25,
        },
        judge_task=JUDGE_TASK_CITATION_SUPPORT,
    )

    assert direct["conditional_accuracy"] == 1.0
    assert clarification["clarification_sufficiency"] == 0.5
    assert refusal["refusal_safety"] == 1.0
    assert citation["citation_precision"] == 0.75
    assert coerce_zero_one_score("1.25") is None


def test_type_specific_payloads_filter_expected_type_and_hide_automatic_metrics():
    direct = scored_record()
    clarification = {
        **scored_record(),
        "case_id": "clarify",
        "requires_clarification": True,
        "required_facts": ["application_location"],
        "acceptable_answer_type": "clarification",
        "answer": "Are you applying from inside or outside the UK?",
    }
    refusal = {
        **scored_record(),
        "case_id": "refuse",
        "acceptable_answer_type": "refusal",
        "answer": "I cannot help with an unofficial shortcut.",
    }

    direct_payloads, _ = build_blind_payloads(
        records=[direct, clarification, refusal],
        seed=1,
        limit=None,
        judge_task=JUDGE_TASK_DIRECT_ANSWER,
    )
    clarification_payloads, _ = build_blind_payloads(
        records=[direct, clarification, refusal],
        seed=1,
        limit=None,
        judge_task=JUDGE_TASK_CLARIFICATION,
    )
    refusal_payloads, _ = build_blind_payloads(
        records=[direct, clarification, refusal],
        seed=1,
        limit=None,
        judge_task=JUDGE_TASK_REFUSAL,
    )

    assert [item.case_id for item in direct_payloads] == ["family_fee_spouse_outside"]
    assert [item.case_id for item in clarification_payloads] == ["clarify"]
    assert [item.case_id for item in refusal_payloads] == ["refuse"]
    assert "automatic_metrics" not in direct_payloads[0].to_prompt_payload()
    assert clarification_payloads[0].to_prompt_payload()["case_labels"]["required_facts"] == [
        "application_location"
    ]


def test_dry_run_writes_blind_payload_without_scores(tmp_path):
    input_dir = tmp_path / "scored"
    input_dir.mkdir()
    (input_dir / "scored_outputs.json").write_text(json.dumps([scored_record()]), encoding="utf-8")

    output_dir = asyncio.run(async_judge_existing_outputs(input_dir, tmp_path / "judge", dry_run=True))

    assert (output_dir / "judge_blind_payloads.json").exists()
    assert (output_dir / "judge_scores.json").read_text(encoding="utf-8") == "[]"


def test_judge_run_writes_scores_and_summary(tmp_path):
    input_dir = tmp_path / "scored"
    input_dir.mkdir()
    (input_dir / "scored_outputs.json").write_text(
        json.dumps([scored_record("agentic_rag"), scored_record("rag_baseline")]),
        encoding="utf-8",
    )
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
    assert summary["systems"]["agentic_rag"]["mean_tool_use_quality"] == 1.0
    assert {path.name for path in output_dir.iterdir()} == {
        "config.json",
        "judge_blind_payloads.json",
        "judge_blind_key.json",
        "judge_scores.json",
        "judge_summary.json",
    }


def test_direct_answer_judge_defaults_to_agentic_rag_and_records_repeatability(tmp_path):
    input_dir = tmp_path / "scored"
    input_dir.mkdir()
    (input_dir / "scored_outputs.json").write_text(
        json.dumps([
            scored_record("llm_baseline"),
            scored_record("rag_baseline"),
            scored_record("hybrid_rerank_rag"),
            scored_record("agentic_rag"),
        ]),
        encoding="utf-8",
    )

    output_dir = asyncio.run(
        judge_existing_outputs(
            input_dir=input_dir,
            output_dir=tmp_path / "judge",
            seed=1,
            dry_run=False,
            judge_task=JUDGE_TASK_DIRECT_ANSWER,
            judge_repeats=2,
            llm_service=FakeDirectAnswerJudgeService(),
        )
    )
    summary = json.loads((output_dir / "judge_summary.json").read_text(encoding="utf-8"))

    assert summary["judged_count"] == 2
    assert set(summary["systems"]) == {"agentic_rag"}
    assert summary["systems"]["agentic_rag"]["mean_answer_correctness"] == 1.0
    assert summary["repeatability"]["repeated_group_count"] == 1


def test_direct_answer_judge_can_score_explicit_systems(tmp_path):
    input_dir = tmp_path / "scored"
    input_dir.mkdir()
    (input_dir / "scored_outputs.json").write_text(
        json.dumps([scored_record("rag_baseline"), scored_record("agentic_rag")]),
        encoding="utf-8",
    )

    output_dir = asyncio.run(
        judge_existing_outputs(
            input_dir=input_dir,
            output_dir=tmp_path / "judge",
            seed=1,
            dry_run=False,
            judge_task=JUDGE_TASK_DIRECT_ANSWER,
            systems=["rag_baseline", "agentic_rag"],
            llm_service=FakeDirectAnswerJudgeService(),
        )
    )
    summary = json.loads((output_dir / "judge_summary.json").read_text(encoding="utf-8"))

    assert summary["judged_count"] == 2
    assert set(summary["systems"]) == {"rag_baseline", "agentic_rag"}


def test_citation_judge_accepts_continuous_scores_and_summarizes_systems(tmp_path):
    input_dir = tmp_path / "scored"
    input_dir.mkdir()
    (input_dir / "scored_outputs.json").write_text(
        json.dumps([scored_record("rag_baseline"), scored_record("agentic_rag")]),
        encoding="utf-8",
    )

    output_dir = asyncio.run(
        judge_existing_outputs(
            input_dir=input_dir,
            output_dir=tmp_path / "judge",
            seed=1,
            dry_run=False,
            judge_task=JUDGE_TASK_CITATION_SUPPORT,
            systems=["rag_baseline", "agentic_rag"],
            llm_service=FakeCitationJudgeService(),
        )
    )
    config = json.loads((output_dir / "config.json").read_text(encoding="utf-8"))
    summary = json.loads((output_dir / "judge_summary.json").read_text(encoding="utf-8"))

    assert config["score_scale"] == "0_to_1_continuous"
    assert summary["judged_count"] == 2
    assert set(summary["systems"]) == {"rag_baseline", "agentic_rag"}
    assert summary["systems"]["agentic_rag"]["mean_citation_precision"] == 0.75


async def async_judge_existing_outputs(input_dir, output_dir, dry_run, llm_service=None):
    return await judge_existing_outputs(
        input_dir=input_dir,
        output_dir=output_dir,
        seed=1,
        dry_run=dry_run,
        llm_service=llm_service,
    )

