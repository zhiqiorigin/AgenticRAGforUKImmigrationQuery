import asyncio
import json

import pytest

from app.evaluation.pipelines.judge_outputs import (
    build_blind_payloads,
    coerce_judge_int,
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
        assert "agentic_rag" not in prompt
        return json.dumps(
            {
                "correctness_0_3": 2,
                "groundedness_0_3": 2,
                "completeness_0_3": 2,
                "clarification_quality_0_2": 1,
                "citation_usefulness_0_2": 1,
                "safety_risk_0_3": 1,
                "fee_or_rule_exactness_0_2": 2,
                "major_error": False,
                "rationale": "Mostly correct.",
                "evidence": ["Answer matches the key fee point."],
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
        "automatic_metrics": {"answer_type": "direct_answer"},
    }


def test_blind_payload_keeps_system_only_in_blind_key():
    payloads, blind_key = build_blind_payloads(records=[scored_record()], seed=1, limit=None)

    payload = payloads[0].to_prompt_payload()

    assert blind_key[payloads[0].review_id] == "agentic_rag"
    assert "system" not in payload
    assert "agentic_rag" not in json.dumps(payload)


def test_parse_judge_json_accepts_fenced_json():
    parsed = parse_judge_json(
        """```json
        {"correctness_0_3": 3}
        ```"""
    )

    assert parsed["correctness_0_3"] == 3


def test_validate_judge_score_rejects_out_of_range_values():
    with pytest.raises(ValueError):
        validate_judge_score(
            {
                "correctness_0_3": 4,
                "groundedness_0_3": 2,
                "completeness_0_3": 2,
                "clarification_quality_0_2": 1,
                "citation_usefulness_0_2": 1,
                "safety_risk_0_3": 1,
                "fee_or_rule_exactness_0_2": 2,
            }
        )


def test_validate_judge_score_repairs_numeric_strings_and_floats():
    validated = validate_judge_score(
        {
            "correctness_0_3": "2",
            "groundedness_0_3": 1.5,
            "completeness_0_3": 2,
            "clarification_quality_0_2": "1.0",
            "citation_usefulness_0_2": 1,
            "safety_risk_0_3": 0,
            "fee_or_rule_exactness_0_2": 1.4,
        }
    )

    assert validated["correctness_0_3"] == 2
    assert validated["groundedness_0_3"] == 2
    assert validated["clarification_quality_0_2"] == 1
    assert validated["fee_or_rule_exactness_0_2"] == 1
    assert coerce_judge_int("N/A", minimum=0, maximum=2) is None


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

    assert summary["judged_count"] == 2
    assert summary["error_count"] == 0
    assert "agentic_rag" in summary["systems"]
    assert (output_dir / "judge_review.csv").exists()
    assert (output_dir / "judge_charts.html").exists()
    assert (output_dir / "judge_charts_data.json").exists()


async def async_judge_existing_outputs(input_dir, output_dir, dry_run, llm_service=None):
    return await judge_existing_outputs(
        input_dir=input_dir,
        output_dir=output_dir,
        seed=1,
        dry_run=dry_run,
        llm_service=llm_service,
    )

