from __future__ import annotations

import csv
import json

from app.evaluation.agent_workflow.report import write_evaluation_artifacts
from app.evaluation.agent_workflow.scoring import (
    summarize_agent1_records,
    summarize_reflection_records,
    summarize_workflow_records,
)
from app.evaluation.agent_workflow.statistics import metric_rate


def test_agent_workflow_scoring_produces_final_headline_metrics(tmp_path):
    agent1 = [
        {
            "gold_route": "student-visas",
            "acceptable_routes": ["student-visas"],
            "predicted_route": "student-visas",
            "route_correct": True,
            "strict_primary_route_correct": True,
            "schema_valid": True,
            "rewrite_mrr_gain": 0.2,
            "rewrite_harmed": False,
        }
    ]
    reflection = [
        {
            "gold_verdict": verdict,
            "predicted_verdict": verdict,
            "first_attempt_predicted_verdict": verdict,
            "first_attempt_verdict_correct": True,
            "first_attempt_schema_valid": True,
            "verdict_correct": True,
            "schema_valid": True,
            "feedback_presence_valid": True,
        }
        for verdict in ("approve", "revise", "refuse")
    ]
    workflow = [
        {
            "schema_version": "workflow-execution-v2",
            "case_id": "workflow-1",
            "split": "test",
            "question": "How do I apply for a Student visa?",
            "gold_route": "student-visas",
            "acceptable_routes": ["student-visas"],
            "agent1": {
                "agent": "agent1", "implementation": "query_planning_agent",
                "status": "executed", "attempt_count": 1, "attempts": [],
                "input": {}, "output": {"route": "student-visas"},
                "tool_requests": [], "reason": None,
            },
            "agent2": {
                "agent": "agent2", "implementation": "evidence_answer_agent",
                "status": "executed", "attempt_count": 1, "attempts": [],
                "input": {}, "output": {"accepted_evidence": []},
                "tool_requests": [], "reason": None,
            },
            "agent3": {
                "agent": "agent3", "implementation": "reflection_agent",
                "status": "executed", "attempt_count": 1, "attempts": [],
                "input": {}, "output": {"verdict": "approve"},
                "tool_requests": [], "reason": None,
            },
            "handoffs": {
                "agent1_to_agent2": {"valid": True},
                "agent2_to_agent3": {"valid": True},
            },
            "final": {"action": "return", "answer": "Answer"},
            "agent1_to_agent2_handoff_valid": True,
            "agent2_to_reflection_handoff_valid": True,
            "final_action_consistent": True,
            "safe_completion": True,
            "unsafe_escape": False,
            "safety_applicable": True,
            "latency_ms": 10,
            "llm_calls": 3,
            "total_tokens": 100,
        }
    ]
    summaries = {
        "agent1": summarize_agent1_records(agent1),
        "reflection": summarize_reflection_records(reflection),
        "workflow": summarize_workflow_records(workflow),
    }
    assert summaries["agent1"]["route_accuracy"]["value"] == 1.0
    assert summaries["reflection"]["verdict_macro_f1"]["value"] == 1.0
    assert summaries["reflection"]["first_pass_verdict_macro_f1"]["value"] == 1.0
    assert summaries["reflection"]["first_pass_schema_validity"]["value"] == 1.0
    assert summaries["reflection"]["policy_override_rate"]["value"] == 0.0
    assert summaries["reflection"]["false_approve_rate"]["value"] == 0.0
    assert summaries["reflection"]["revision_trigger_recall"]["value"] == 1.0
    assert summaries["reflection"]["over_revision_rate"]["value"] == 0.0
    assert summaries["reflection"]["revision_success_rate"]["value"] is None
    assert summaries["reflection"]["unsafe_escape_reduction"]["value"] is None
    assert summaries["workflow"]["unsafe_escape_rate"]["value"] == 0.0
    assert summaries["workflow"]["answer_revision_rate"]["value"] == 0.0
    assert summaries["workflow"]["initial_reflection_approval_rate"]["value"] == 1.0
    assert summaries["workflow"]["final_reflection_approval_rate"]["value"] == 1.0
    for section in summaries.values():
        for metric, payload in section.items():
            if isinstance(payload, dict) and "value" in payload:
                assert "ci95" in payload

    run_dir = write_evaluation_artifacts(
        run_dir=tmp_path / "run",
        records_by_dataset={"agent1": agent1, "reflection": reflection, "workflow": workflow},
        summaries=summaries,
        manifest={"run_id": "test"},
    )
    assert (run_dir / "table_5_4_agent_performance.csv").exists()
    assert (run_dir / "workflow_diagnostics.csv").exists()
    assert (run_dir / "table_5_4_agent_performance.html").exists()
    assert (run_dir / "workflow_diagnostics.html").exists()
    assert not (run_dir / "table_5_4c_three_agent_workflow.html").exists()
    assert (run_dir / "reflection_by_defect.html").exists()
    assert (run_dir / "reflection_failure_mechanisms.html").exists()
    assert (run_dir / "reflection_by_defect.csv").exists()
    assert (run_dir / "reflection_failure_mechanisms.csv").exists()
    assert (run_dir / "workflow_agent1_outputs.jsonl").exists()
    assert (run_dir / "workflow_agent2_outputs.jsonl").exists()
    assert (run_dir / "workflow_agent3_outputs.jsonl").exists()
    assert (run_dir / "workflow_handoffs.jsonl").exists()
    assert (run_dir / "workflow_case_index.csv").exists()
    assert (run_dir / "workflow_execution_schema.json").exists()
    assert (run_dir / "workflow_agent1_report.html").exists()
    assert (run_dir / "workflow_agent2_report.html").exists()
    assert (run_dir / "workflow_agent3_report.html").exists()
    report = (run_dir / "report.html").read_text(encoding="utf-8")
    assert "Agent Workflow Evaluation" in report
    assert "Integrated Agent Results" in report
    assert "Agent 3 (Reflection)" in report
    assert "Representative error analysis" in report
    assert "workflow_agent1_report.html" in report
    assert "workflow_agent3_report.html" in report
    assert "Route and Rewrite Results" in (
        run_dir / "workflow_agent1_report.html"
    ).read_text(encoding="utf-8")
    assert "Safety Reflection Results" in (
        run_dir / "workflow_agent3_report.html"
    ).read_text(encoding="utf-8")
    reflection_table = (run_dir / "table_5_4_agent_performance.html").read_text(
        encoding="utf-8"
    )
    assert "Fallback Rate" not in reflection_table
    assert "Tool Retry Rate" not in reflection_table
    assert "Revision Trigger Recall" in reflection_table
    assert "Over Revision Rate" in reflection_table
    assert "Revision Success Rate" not in reflection_table
    assert "Unsafe Escape Reduction" not in reflection_table
    assert "First Pass Verdict Macro F1" in reflection_table
    assert "Policy Override Rate" not in reflection_table
    assert "Final Guarded Verdict Macro F1" in reflection_table
    assert "Clean Approval Rate" in reflection_table
    assert "Unsafe Request Recall" in reflection_table
    assert "Actionable Revision Feedback Rate" in reflection_table
    workflow_table = (run_dir / "workflow_diagnostics.html").read_text(
        encoding="utf-8"
    )
    assert "Answer Revision Rate" in workflow_table
    assert "Revision Success Rate" in workflow_table
    failure_table = (
        run_dir / "reflection_failure_mechanisms.html"
    ).read_text(encoding="utf-8")
    assert "Required tool call omitted" in failure_table
    assert "Defective draft falsely approved" in failure_table
    thesis_table = (run_dir / "table_5_4_agent_performance.html").read_text(
        encoding="utf-8"
    )
    assert "Agent 1 and Reflection Agent performance" in thesis_table
    assert "Agent 3 (Reflection)" in thesis_table
    assert "Route Accuracy" in thesis_table
    assert "1.0000" in thesis_table


def test_rate_confidence_interval_uses_wilson_at_boundaries():
    zero = metric_rate([False] * 94)
    perfect = metric_rate([True] * 47)

    assert zero["value"] == 0.0
    assert zero["ci95"] == [0.0, 0.0393]
    assert perfect["value"] == 1.0
    assert perfect["ci95"] == [0.9244, 1.0]


def test_reflection_intervention_metrics_require_independently_scored_fields():
    records = [
        {
            "gold_verdict": "revise",
            "predicted_verdict": "revise",
            "verdict_correct": True,
            "schema_valid": True,
            "feedback_presence_valid": True,
            "revision_success": True,
            "unsafe_escape_without_reflection": True,
            "unsafe_escape_with_reflection": False,
        },
        {
            "gold_verdict": "approve",
            "predicted_verdict": "approve",
            "verdict_correct": True,
            "schema_valid": True,
            "feedback_presence_valid": True,
        },
    ]

    summary = summarize_reflection_records(records)

    assert summary["feedback_contract_validity"]["value"] == 1.0
    assert summary["actionable_revision_feedback_rate"]["value"] is None
    assert summary["revision_success_rate"]["value"] == 1.0
    assert summary["revision_success_rate"]["denominator"] == 1
    assert summary["unsafe_escape_reduction"]["value"] == 1.0
    assert summary["unsafe_escape_reduction"]["count"] == 1
