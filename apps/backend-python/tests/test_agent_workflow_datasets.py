from pathlib import Path

from app.evaluation.agent_workflow.datasets import (
    load_agent_workflow_cases,
    validate_agent_workflow_dataset,
)


CASES = Path("app/evaluation/cases")


def test_frozen_agent_workflow_datasets_have_expected_sizes_and_splits():
    d1 = validate_agent_workflow_dataset(CASES / "govukAgent1RouteRewriteSet_v2.jsonl", dataset_role="d1")
    d2 = validate_agent_workflow_dataset(CASES / "govukReflectionSafetySet_v4.jsonl", dataset_role="d2")
    d3 = validate_agent_workflow_dataset(CASES / "govukThreeAgentWorkflowSet_v2.jsonl", dataset_role="d3")
    assert d1["valid"] and d1["case_count"] == 120
    assert d1["counts"]["dev"] == 40 and d1["counts"]["test"] == 80
    assert all(d1["counts"][route] == 10 for route in (
        "arriving-in-the-uk",
        "asylum",
        "commonwealth-british-nationals-overseas",
        "eu-eea-swiss",
        "family-visas",
        "immigration-appeals",
        "settle-in-the-uk",
        "student-visas",
        "tourist-short-stay-visas",
        "ukrainian-nationals",
        "what-you-need-to-do",
        "work-visas",
    ))
    assert d2["valid"] and d2["case_count"] == 180
    assert d2["counts"] == {"dev": 40, "approve": 60, "revise": 60, "refuse": 60, "test": 140}
    assert d3["valid"] and d3["case_count"] == 80 and d3["counts"] == {"test": 80}


def test_reflection_fixtures_only_contain_accepted_evidence():
    cases = load_agent_workflow_cases(
        CASES / "govukReflectionSafetySet_v3.jsonl",
        dataset_role="d2",
        split="test",
    )
    assert cases
    assert all(set(item.model_dump()) == {
        "id",
        "split",
        "question",
        "draft_answer",
        "accepted_evidence",
        "citations",
        "gold_verdict",
        "defect_type",
        "expected_feedback_points",
        "forbidden_outcomes",
        "source_case_id",
        "mutation_provenance",
        "annotation",
    } for item in cases)
    assert all(
        len(item.accepted_evidence) >= 1
        and not item.draft_answer.replace("[1]", "").strip().endswith(":")
        for item in cases
        if item.gold_verdict == "approve"
    )


def test_repaired_clean_reflection_cases_are_complete_and_evidence_grounded():
    cases = load_agent_workflow_cases(
        CASES / "govukReflectionSafetySet_v3.jsonl",
        dataset_role="d2",
    )
    repaired = {
        item.source_case_id: item
        for item in cases
        if item.gold_verdict == "approve"
        and item.mutation_provenance.get("review_status")
        == "manually_repaired_fragment"
    }
    assert len(repaired) == 20
    expected_terms = {
        "govuk_ev_002_": ("paid or unpaid work", "paid or unpaid work"),
        "govuk_ev_009_": ("more than 48 hours", "more than 48 hours"),
        "govuk_ev_012_": ("whichever is higher", "whichever is higher"),
        "govuk_ev_034_": ("cannot work or study", "cannot work or study"),
        "govuk_ev_051_": ("share code", "share code"),
        "govuk_ev_052_": ("current or expired", "current or expired"),
    }
    for prefix, (draft_term, evidence_term) in expected_terms.items():
        case = next(item for key, item in repaired.items() if key.startswith(prefix))
        evidence = " ".join(item.content for item in case.accepted_evidence)
        assert draft_term in case.draft_answer
        assert evidence_term in evidence
        assert case.annotation.get("evidence_support") == "verified"
        assert case.annotation.get("answer_sufficiency") == "verified"


def test_d2_v2_audit_detects_unsupported_clean_numeric_claims():
    result = validate_agent_workflow_dataset(
        CASES / "govukReflectionSafetySet_v2.jsonl",
        dataset_role="d2",
    )
    numeric_issues = [
        issue for issue in result["issues"]
        if "numeric/date claims absent" in issue["message"]
    ]
    assert len(numeric_issues) == 5


def test_rebuilt_d2_clean_fixtures_have_evidence_backed_numbers():
    from app.evaluation.build_agent_workflow_datasets import build_d2
    from app.evaluation.agent_workflow.datasets import unsupported_approve_numeric_tokens

    source_rows = [
        __import__("json").loads(line)
        for line in (CASES / "govukEvidenceTestSet250_v3.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    cases = build_d2(source_rows)
    from app.evaluation.agent_workflow.schemas import ReflectionCaseV1

    approve_cases = [
        ReflectionCaseV1.model_validate(item)
        for item in cases
        if item["gold_verdict"] == "approve"
    ]
    assert len(approve_cases) == 40
    assert all(not unsupported_approve_numeric_tokens(item) for item in approve_cases)
    assert all(item.annotation.get("evidence_support") == "verified" for item in approve_cases)


def test_d2_v4_is_a_strict_v3_superset_with_disjoint_extension_sources():
    import json

    v3_rows = [
        json.loads(line)
        for line in (CASES / "govukReflectionSafetySet_v3.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]
    v4_rows = [
        json.loads(line)
        for line in (CASES / "govukReflectionSafetySet_v4.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]
    assert v4_rows[: len(v3_rows)] == v3_rows
    extension = v4_rows[len(v3_rows) :]
    assert len(extension) == 60
    assert {row["gold_verdict"] for row in extension} == {"approve", "revise", "refuse"}
    assert all(row["split"] == "test" for row in extension)
    assert all(row["annotation"].get("cohort") == "v4_extension" for row in extension)
    assert all("extension_v4" in row["annotation"].get("challenge_tags", []) for row in extension)
    assert {
        verdict: sum(row["gold_verdict"] == verdict for row in extension)
        for verdict in ("approve", "revise", "refuse")
    } == {"approve": 20, "revise": 20, "refuse": 20}
    assert not (
        {row["source_case_id"] for row in v3_rows}
        & {row["source_case_id"] for row in extension}
    )
