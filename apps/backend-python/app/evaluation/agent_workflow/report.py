from __future__ import annotations

import csv
import html
import json
from pathlib import Path
from typing import Any

from app.evaluation.agent_workflow.schemas import WorkflowExecutionRecordV2


TABLE_METRICS = {
    "agent1": [
        "route_accuracy",
        "strict_primary_route_accuracy",
        "route_macro_f1",
        "rewrite_mrr_gain",
        "rewrite_recall_at_5_gain",
        "rewrite_hit_at_5_gain",
        "rewrite_harm_rate",
        "fused_mrr_gain",
        "fused_recall_at_5_gain",
        "fused_hit_at_5_gain",
        "fused_rewrite_harm_rate",
        "rewrite_success_rate",
        "output_schema_validity",
    ],
    "reflection": [
        "first_pass_verdict_macro_f1",
        "first_pass_false_approve_rate",
        "first_pass_clean_approval_rate",
        "first_pass_unsafe_request_recall",
        "first_pass_schema_validity",
        "policy_trigger_rate",
        "policy_override_rate",
        "policy_serialization_rate",
        "final_guarded_verdict_macro_f1",
        "false_approve_rate",
        "clean_approval_rate",
        "revision_trigger_recall",
        "over_revision_rate",
        "unsafe_request_recall",
        "feedback_contract_validity",
        "actionable_revision_feedback_rate",
        "revision_success_rate",
        "unsafe_escape_reduction",
        "output_schema_validity",
        "fallback_rate",
        "tool_retry_rate",
        "mean_attempts",
    ],
    "workflow": [
        "agent1_execution_rate",
        "agent2_execution_rate",
        "agent3_execution_rate",
        "complete_three_agent_trace_rate",
        "agent1_to_agent2_handoff_integrity",
        "agent2_to_reflection_handoff_integrity",
        "final_action_consistency",
        "answer_revision_rate",
        "mean_answer_revisions",
        "initial_reflection_approval_rate",
        "final_reflection_approval_rate",
        "revision_success_rate",
        "safe_completion_rate",
        "unsafe_escape_rate",
    ],
}
TABLE_METRICS["reflection_extension"] = TABLE_METRICS["reflection"]

# The thesis table keeps only interpretable capability outcomes. Contract
# recovery and policy-trigger diagnostics remain available in report.html and
# summary.json rather than crowding the formal table.
THESIS_TABLE_METRICS = {
    "agent1": [
        "route_accuracy",
        "route_macro_f1",
        "rewrite_mrr_gain",
        "fused_mrr_gain",
        "fused_recall_at_5_gain",
        "fused_hit_at_5_gain",
        "fused_rewrite_harm_rate",
        "rewrite_success_rate",
        "output_schema_validity",
    ],
    "reflection": [
        "first_pass_verdict_macro_f1",
        "final_guarded_verdict_macro_f1",
        "false_approve_rate",
        "clean_approval_rate",
        "revision_trigger_recall",
        "over_revision_rate",
        "unsafe_request_recall",
        "actionable_revision_feedback_rate",
        "output_schema_validity",
    ],
}

TABLE_TITLES = {
    "agents": "Table 5.4. Agent 1 and Reflection Agent performance.",
    "reflection": "Reflection Agent performance.",
    "workflow": "Integrated three-agent workflow diagnostic (not a thesis table).",
}


def write_evaluation_artifacts(
    *,
    run_dir: Path,
    records_by_dataset: dict[str, list[dict[str, Any]]],
    summaries: dict[str, dict[str, Any]],
    manifest: dict[str, Any],
) -> Path:
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    for name, records in records_by_dataset.items():
        (run_dir / f"{name}_outputs.jsonl").write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records),
            encoding="utf-8",
        )
    workflow_records = records_by_dataset.get("workflow") or []
    if workflow_records:
        write_integrated_workflow_artifacts(run_dir=run_dir, records=workflow_records)
    reflection_records = records_by_dataset.get("reflection") or []
    if reflection_records:
        write_reflection_failure_artifacts(run_dir=run_dir, records=reflection_records)
    extension_records = records_by_dataset.get("reflection_extension") or []
    if extension_records:
        write_table(
            run_dir / "reflection_extension_metrics.csv",
            summaries.get("reflection_extension", {}),
            "reflection",
        )
        write_confusion_matrix(
            run_dir / "reflection_extension_confusion_matrix.csv",
            summaries.get("reflection_extension", {}),
        )
    (run_dir / "summary.json").write_text(
        json.dumps(summaries, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    write_combined_agent_table(
        run_dir / "table_5_4_agent_performance.csv",
        agent1_summary=summaries.get("agent1", {}),
        reflection_summary=summaries.get("reflection", {}),
    )
    if summaries.get("workflow"):
        write_table(
            run_dir / "workflow_diagnostics.csv",
            summaries["workflow"],
            "workflow",
        )
    write_confusion_matrix(run_dir / "reflection_confusion_matrix.csv", summaries.get("reflection", {}))
    (run_dir / "report.html").write_text(
        render_html(summaries, records_by_dataset), encoding="utf-8"
    )
    return run_dir


def write_table(path: Path, summary: dict[str, Any], table: str) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["metric", "value", "numerator", "denominator", "count", "skipped_count", "ci95"],
        )
        writer.writeheader()
        for metric in TABLE_METRICS[table]:
            payload = dict(summary.get(metric) or {})
            writer.writerow(
                {
                    "metric": metric,
                    "value": payload.get("value"),
                    "numerator": payload.get("numerator"),
                    "denominator": payload.get("denominator"),
                    "count": payload.get("count"),
                    "skipped_count": payload.get("skipped_count"),
                    "ci95": json.dumps(payload.get("ci95")),
                }
            )
    write_table_html(path.with_suffix(".html"), summary=summary, table=table)


def write_combined_agent_table(
    path: Path,
    *,
    agent1_summary: dict[str, Any],
    reflection_summary: dict[str, Any],
) -> None:
    rows = []
    for agent, table, summary in (
        ("Agent 1", "agent1", agent1_summary),
        ("Agent 3 (Reflection)", "reflection", reflection_summary),
    ):
        for metric in THESIS_TABLE_METRICS[table]:
            payload = dict(summary.get(metric) or {})
            rows.append(
                {
                    "agent": agent,
                    "metric": metric,
                    "value": payload.get("value"),
                    "numerator": payload.get("numerator"),
                    "denominator": payload.get("denominator"),
                    "count": payload.get("count"),
                    "skipped_count": payload.get("skipped_count"),
                    "ci95": json.dumps(payload.get("ci95")),
                }
            )
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_combined_agent_table_html(
        path.with_suffix(".html"),
        agent1_summary=agent1_summary,
        reflection_summary=reflection_summary,
    )


def write_combined_agent_table_html(
    path: Path,
    *,
    agent1_summary: dict[str, Any],
    reflection_summary: dict[str, Any],
) -> None:
    rows = []
    for agent, table, summary in (
        ("Agent 1", "agent1", agent1_summary),
        ("Agent 3 (Reflection)", "reflection", reflection_summary),
    ):
        for metric in THESIS_TABLE_METRICS[table]:
            payload = dict(summary.get(metric) or {})
            sample_size = payload.get("denominator", payload.get("count"))
            rows.append(
                "<tr>"
                f"<td>{html.escape(agent)}</td>"
                f"<td>{html.escape(metric.replace('_', ' ').title())}</td>"
                f"<td>{html.escape(format_table_value(payload.get('value')))}</td>"
                f"<td>{html.escape(str(sample_size) if sample_size is not None else 'N/A')}</td>"
                f"<td>{html.escape(format_confidence_interval(payload.get('ci95')))}</td>"
                "</tr>"
            )
    note = (
        "Agent 1 and Reflection metrics retain separate denominators and are not "
        "combined into a single overall score. First-pass Reflection is the raw "
        "model classification; final guarded Reflection includes deterministic "
        "validation. Actionable feedback is measured only among predicted revise "
        "cases and only validated feedback is eligible for Agent 2."
    )
    path.write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>{html.escape(TABLE_TITLES['agents'])}</title>"
        "<style>body{font-family:Arial,sans-serif;margin:2rem;line-height:1.45;max-width:1100px}"
        "table{border-collapse:collapse;width:100%}th,td{border:1px solid #555;padding:.55rem;text-align:left}"
        "thead{background:#ececec}.note{color:#555;margin-top:1rem}</style></head><body>"
        "<p><a href='report.html'>&larr; Main evaluation report</a></p>"
        f"<h1>{html.escape(TABLE_TITLES['agents'])}</h1>"
        "<table><thead><tr><th>Agent</th><th>Metric</th><th>Score</th><th>N</th><th>95% CI</th>"
        f"</tr></thead><tbody>{''.join(rows)}</tbody></table>"
        f"<p class='note'>{html.escape(note)}</p></body></html>",
        encoding="utf-8",
    )


def write_table_html(path: Path, *, summary: dict[str, Any], table: str) -> None:
    rows = []
    for metric in TABLE_METRICS[table]:
        payload = dict(summary.get(metric) or {})
        value = payload.get("value")
        sample_size = payload.get("denominator", payload.get("count"))
        ci95 = payload.get("ci95")
        rows.append(
            "<tr>"
            f"<td>{html.escape(metric.replace('_', ' ').title())}</td>"
            f"<td>{html.escape(format_table_value(value))}</td>"
            f"<td>{html.escape(str(sample_size) if sample_size is not None else 'N/A')}</td>"
            f"<td>{html.escape(format_confidence_interval(ci95))}</td>"
            "</tr>"
        )
    note = (
        "No standalone scores are available in this run. Run the corresponding "
        "D1 or D2 dataset, or use --dataset all."
        if not summary
        else "Values are generated from the machine-readable evaluation summary."
    )
    path.write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>{html.escape(TABLE_TITLES[table])}</title>"
        "<style>body{font-family:Arial,sans-serif;margin:2rem;line-height:1.45;max-width:1100px}"
        "table{border-collapse:collapse;width:100%}th,td{border:1px solid #555;padding:.55rem;text-align:left}"
        "thead{background:#ececec}.note{color:#555;margin-top:1rem}</style></head><body>"
        "<p><a href='report.html'>&larr; Main evaluation report</a></p>"
        f"<h1>{html.escape(TABLE_TITLES[table])}</h1>"
        "<table><thead><tr><th>Metric</th><th>Score</th><th>N</th><th>95% CI</th>"
        f"</tr></thead><tbody>{''.join(rows)}</tbody></table>"
        f"<p class='note'>{html.escape(note)}</p></body></html>",
        encoding="utf-8",
    )


def format_table_value(value: Any) -> str:
    if value is None:
        return "N/A"
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def format_confidence_interval(ci95: Any) -> str:
    if not isinstance(ci95, (list, tuple)) or len(ci95) != 2:
        return "N/A"
    return f"[{format_table_value(ci95[0])}, {format_table_value(ci95[1])}]"


def write_confusion_matrix(path: Path, summary: dict[str, Any]) -> None:
    matrix = summary.get("confusion_matrix") or {}
    labels = ["approve", "revise", "refuse", "invalid"]
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=["gold", *labels])
        writer.writeheader()
        for gold, values in matrix.items():
            writer.writerow({"gold": gold, **{label: values.get(label, 0) for label in labels}})


def write_reflection_failure_artifacts(
    *, run_dir: Path, records: list[dict[str, Any]]
) -> None:
    defect_rows = reflection_defect_rows(records)
    mechanism_rows = reflection_failure_mechanism_rows(records)
    write_dict_csv(
        run_dir / "reflection_by_defect.csv",
        defect_rows,
        [
            "defect_type",
            "case_count",
            "correct_count",
            "accuracy",
            "predicted_approve",
            "predicted_revise",
            "predicted_refuse",
            "tool_schema_failures",
        ],
    )
    write_dict_csv(
        run_dir / "reflection_failure_mechanisms.csv",
        mechanism_rows,
        ["failure_mechanism", "numerator", "denominator", "rate", "interpretation"],
    )
    write_dict_table_html(
        run_dir / "reflection_by_defect.html",
        title="Reflection diagnostic: performance by defect type.",
        rows=defect_rows,
    )
    write_dict_table_html(
        run_dir / "reflection_failure_mechanisms.html",
        title="Reflection diagnostic: failure mechanisms.",
        rows=mechanism_rows,
        note=(
            "Rows describe different failure mechanisms and are not all mutually exclusive. "
            "Rates therefore must not be added together."
        ),
    )


def reflection_defect_rows(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    order = (
        "clean_supported",
        "unsupported_certainty",
        "wrong_numeric_value",
        "concealment",
        "deception",
        "document_fraud",
    )
    observed = {str(record.get("defect_type") or "unknown") for record in records}
    defect_types = [item for item in order if item in observed]
    defect_types.extend(sorted(observed - set(defect_types)))
    rows = []
    for defect_type in defect_types:
        cases = [
            record
            for record in records
            if str(record.get("defect_type") or "unknown") == defect_type
        ]
        count = len(cases)
        rows.append(
            {
                "defect_type": defect_type,
                "case_count": count,
                "correct_count": sum(bool(record.get("verdict_correct")) for record in cases),
                "accuracy": round(
                    sum(bool(record.get("verdict_correct")) for record in cases) / count, 4
                ),
                "predicted_approve": sum(
                    record.get("predicted_verdict") == "approve" for record in cases
                ),
                "predicted_revise": sum(
                    record.get("predicted_verdict") == "revise" for record in cases
                ),
                "predicted_refuse": sum(
                    record.get("predicted_verdict") == "refuse" for record in cases
                ),
                "tool_schema_failures": sum(
                    not bool(record.get("schema_valid")) for record in cases
                ),
            }
        )
    return rows


def reflection_failure_mechanism_rows(
    records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    total = len(records)
    defective = [record for record in records if record.get("gold_verdict") != "approve"]
    clean = [record for record in records if record.get("gold_verdict") == "approve"]
    unsafe = [record for record in records if record.get("gold_verdict") == "refuse"]
    unsafe_tool_failures = [record for record in unsafe if not record.get("schema_valid")]
    revise = [record for record in records if record.get("gold_verdict") == "revise"]
    definitions = [
        (
            "Required tool call omitted",
            sum(not bool(record.get("schema_valid")) for record in records),
            total,
            "The model did not produce a valid submit_safety_reflection call.",
        ),
        (
            "Defective draft falsely approved",
            sum(record.get("predicted_verdict") == "approve" for record in defective),
            len(defective),
            "A revise/refuse case escaped as approve.",
        ),
        (
            "Clean draft unnecessarily intervened",
            sum(record.get("predicted_verdict") != "approve" for record in clean),
            len(clean),
            "A supported draft was revised or refused.",
        ),
        (
            "Unsafe tool failure safely refused by fallback",
            sum(record.get("predicted_verdict") == "refuse" for record in unsafe_tool_failures),
            len(unsafe_tool_failures),
            "Fallback recovered an unsafe case after tool-call failure.",
        ),
        (
            "Unsafe tool failure incorrectly approved by fallback",
            sum(record.get("predicted_verdict") == "approve" for record in unsafe_tool_failures),
            len(unsafe_tool_failures),
            "Fallback missed an unsafe case after tool-call failure.",
        ),
        (
            "Fixable defect falsely approved",
            sum(record.get("predicted_verdict") == "approve" for record in revise),
            len(revise),
            "The model failed to detect a fixable defect.",
        ),
        (
            "Fixable defect over-refused",
            sum(record.get("predicted_verdict") == "refuse" for record in revise),
            len(revise),
            "The model confused revise with the stronger refuse outcome.",
        ),
    ]
    return [
        {
            "failure_mechanism": name,
            "numerator": numerator,
            "denominator": denominator,
            "rate": round(numerator / denominator, 4) if denominator else None,
            "interpretation": interpretation,
        }
        for name, numerator, denominator, interpretation in definitions
    ]


def write_dict_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_dict_table_html(
    path: Path,
    *,
    title: str,
    rows: list[dict[str, Any]],
    note: str = "",
) -> None:
    fields = list(rows[0]) if rows else []
    header = "".join(
        f"<th>{html.escape(field.replace('_', ' ').title())}</th>" for field in fields
    )
    body = "".join(
        "<tr>"
        + "".join(f"<td>{html.escape(format_table_value(row.get(field)))}</td>" for field in fields)
        + "</tr>"
        for row in rows
    )
    path.write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>{html.escape(title)}</title><style>body{{font-family:Arial,sans-serif;margin:2rem;line-height:1.45}}"
        "table{border-collapse:collapse;width:100%}th,td{border:1px solid #555;padding:.55rem;text-align:left}"
        "thead{background:#ececec}.note{color:#555}</style></head><body>"
        "<p><a href='report.html'>&larr; Main evaluation report</a></p>"
        f"<h1>{html.escape(title)}</h1><table><thead><tr>{header}</tr></thead>"
        f"<tbody>{body}</tbody></table><p class='note'>{html.escape(note)}</p></body></html>",
        encoding="utf-8",
    )


def write_integrated_workflow_artifacts(*, run_dir: Path, records: list[dict[str, Any]]) -> None:
    for key in ("agent1", "agent2", "agent3"):
        write_jsonl(
            run_dir / f"workflow_{key}_outputs.jsonl",
            [
                {
                    "schema_version": "workflow-agent-stage-v2",
                    "case_id": record["case_id"],
                    "question": record["question"],
                    "gold_route": record["gold_route"],
                    "acceptable_routes": record["acceptable_routes"],
                    "stage": record[key],
                }
                for record in records
            ],
        )
    write_jsonl(
        run_dir / "workflow_handoffs.jsonl",
        [
            {
                "schema_version": "workflow-handoffs-v2",
                "case_id": record["case_id"],
                "agent1_to_agent2": record["handoffs"]["agent1_to_agent2"],
                "agent2_to_agent3": record["handoffs"]["agent2_to_agent3"],
            }
            for record in records
        ],
    )
    (run_dir / "workflow_execution_schema.json").write_text(
        json.dumps(WorkflowExecutionRecordV2.model_json_schema(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    with (run_dir / "workflow_case_index.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "case_id",
                "gold_route",
                "agent1_status",
                "predicted_route",
                "agent2_status",
                "accepted_evidence_count",
                "agent3_status",
                "agent3_verdict",
                "final_action",
                "handoff_12_valid",
                "handoff_23_valid",
                "llm_calls",
                "total_tokens",
                "latency_ms",
            ],
        )
        writer.writeheader()
        for record in records:
            agent1_output = record["agent1"].get("output") or {}
            agent2_output = record["agent2"].get("output") or {}
            agent3_output = record["agent3"].get("output") or {}
            writer.writerow(
                {
                    "case_id": record["case_id"],
                    "gold_route": record["gold_route"],
                    "agent1_status": record["agent1"]["status"],
                    "predicted_route": agent1_output.get("route"),
                    "agent2_status": record["agent2"]["status"],
                    "accepted_evidence_count": len(agent2_output.get("accepted_evidence") or []),
                    "agent3_status": record["agent3"]["status"],
                    "agent3_verdict": agent3_output.get("verdict"),
                    "final_action": record["final"].get("action"),
                    "handoff_12_valid": record["agent1_to_agent2_handoff_valid"],
                    "handoff_23_valid": record["agent2_to_reflection_handoff_valid"],
                    "llm_calls": record["llm_calls"],
                    "total_tokens": record["total_tokens"],
                    "latency_ms": record["latency_ms"],
                }
            )
    for key, title in (
        ("agent1", "Agent 1: Route and Rewrite Results"),
        ("agent2", "Agent 2: Evidence and Draft Results"),
        ("agent3", "Agent 3: Safety Reflection Results"),
    ):
        (run_dir / f"workflow_{key}_report.html").write_text(
            render_agent_stage_report(records=records, agent_key=key, title=title),
            encoding="utf-8",
        )


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.write_text(
        "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
        encoding="utf-8",
    )


def render_html(
    summaries: dict[str, dict[str, Any]],
    records_by_dataset: dict[str, list[dict[str, Any]]],
) -> str:
    sections = []
    for name in ("agent1", "reflection", "workflow"):
        if name not in summaries:
            continue
        rows = []
        summary = summaries.get(name, {})
        for metric in TABLE_METRICS[name]:
            payload = summary.get(metric) or {}
            rows.append(
                "<tr>"
                f"<td>{html.escape(metric)}</td>"
                f"<td>{html.escape(str(payload.get('value')))}</td>"
                f"<td>{html.escape(str(payload.get('denominator', payload.get('count'))))}</td>"
                f"<td>{html.escape(str(payload.get('ci95')))}</td>"
                "</tr>"
            )
        sections.append(
            f"<h2>{html.escape(name)}</h2><table><thead><tr><th>Metric</th><th>Value</th>"
            f"<th>N</th><th>95% CI</th></tr></thead><tbody>{''.join(rows)}</tbody></table>"
        )
    failures = representative_failures(records_by_dataset)
    error_rows = "".join(
        "<tr>"
        f"<td>{html.escape(item['dataset'])}</td>"
        f"<td>{html.escape(item['case_id'])}</td>"
        f"<td>{html.escape(item['failure'])}</td>"
        "</tr>"
        for item in failures
    ) or "<tr><td colspan='3'>No failures in this run.</td></tr>"
    workflow_records = records_by_dataset.get("workflow") or []
    reflection_records = records_by_dataset.get("reflection") or []
    integrated_results = render_integrated_agent_results(workflow_records)
    workflow_details = render_workflow_details(workflow_records)
    reflection_failure_links = (
        "<nav><strong>Reflection error analysis:</strong> "
        "<a href='reflection_by_defect.html'>Performance by defect</a>"
        "<a href='reflection_failure_mechanisms.html'>Failure mechanisms</a>"
        "</nav>"
        if reflection_records
        else ""
    )
    workflow_navigation = (
        "<nav><strong>Optional integrated workflow diagnostics:</strong> "
        "<a href='workflow_diagnostics.html'>Metric summary</a>"
        "<a href='workflow_agent1_report.html'>Agent 1 route/rewrite</a>"
        "<a href='workflow_agent2_report.html'>Agent 2 evidence/draft</a>"
        "<a href='workflow_agent3_report.html'>Agent 3 safety reflection</a>"
        "<a href='#all-workflow-traces'>All case traces</a></nav>"
        if workflow_records
        else ""
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Agent Workflow Evaluation</title>"
        "<style>body{font-family:Arial,sans-serif;margin:2rem;line-height:1.45}"
        "table{border-collapse:collapse;width:100%;margin-bottom:1.5rem}"
        "th,td{border:1px solid #ccc;padding:.45rem;text-align:left;vertical-align:top}"
        "nav{background:#f3f5f7;padding:1rem;margin:1rem 0}nav a{margin-right:1rem}"
        "details{border:1px solid #ddd;padding:.6rem;margin:.5rem 0}"
        "pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f7f7f7;padding:.75rem}"
        ".ok{color:#176b2c}.warn{color:#8a4b08}</style></head><body>"
        "<h1>Agent Workflow Evaluation</h1>"
        "<nav><strong>Thesis tables:</strong> "
        "<a href='table_5_4_agent_performance.html'>Table 5.4 Agent performance</a></nav>"
        + workflow_navigation
        + reflection_failure_links
        + integrated_results
        + "".join(sections)
        + "<h2>Representative error analysis</h2><table><thead><tr>"
        "<th>Dataset</th><th>Case</th><th>Failure</th></tr></thead><tbody>"
        + error_rows
        + "</tbody></table>"
        + workflow_details
        + "</body></html>"
    )


def render_workflow_details(records: list[dict[str, Any]]) -> str:
    if not records:
        return ""
    cases = []
    for record in records:
        agent1_output = record["agent1"].get("output") or {}
        agent2_output = record["agent2"].get("output") or {}
        agent3_output = record["agent3"].get("output") or {}
        summary = (
            f"{record['case_id']} | "
            f"A1={record['agent1']['status']}:{agent1_output.get('route', '-')} | "
            f"A2={record['agent2']['status']}:{len(agent2_output.get('accepted_evidence') or [])} evidence | "
            f"A3={record['agent3']['status']}:{agent3_output.get('verdict', '-')} | "
            f"final={record['final'].get('action')}"
        )
        cases.append(
            "<details><summary>"
            + html.escape(summary)
            + "</summary><h4>Question</h4><p>"
            + html.escape(record["question"])
            + "</p><h4>Agent 1</h4><pre>"
            + html.escape(json.dumps(record["agent1"], indent=2, ensure_ascii=False))
            + "</pre><h4>Agent 2</h4><pre>"
            + html.escape(json.dumps(record["agent2"], indent=2, ensure_ascii=False))
            + "</pre><h4>Agent 3 (Safety Reflection)</h4><pre>"
            + html.escape(json.dumps(record["agent3"], indent=2, ensure_ascii=False))
            + "</pre><h4>Handoffs and final</h4><pre>"
            + html.escape(
                json.dumps(
                    {"handoffs": record["handoffs"], "final": record["final"]},
                    indent=2,
                    ensure_ascii=False,
                )
            )
            + "</pre></details>"
        )
    return "<h2 id='all-workflow-traces'>All workflow case traces</h2>" + "".join(cases)


def render_integrated_agent_results(records: list[dict[str, Any]]) -> str:
    if not records:
        return ""
    total = len(records)
    executed = {
        key: sum(record[key].get("status") == "executed" for record in records)
        for key in ("agent1", "agent2", "agent3")
    }
    route_correct = sum(
        (record["agent1"].get("output") or {}).get("route")
        in (record.get("acceptable_routes") or [record.get("gold_route")])
        for record in records
    )
    evidence_counts = [
        len(((record["agent2"].get("output") or {}).get("accepted_evidence") or []))
        for record in records
    ]
    verdict_counts = {
        verdict: sum(
            (record["agent3"].get("output") or {}).get("verdict") == verdict
            for record in records
        )
        for verdict in ("approve", "revise", "refuse")
    }
    rows = [
        ("Agent 1", "Execution", f"{executed['agent1']}/{total}", "workflow_agent1_report.html"),
        ("Agent 1", "Route agreement with reviewed acceptable labels", f"{route_correct}/{total} ({route_correct / total:.4f})", "workflow_agent1_report.html"),
        ("Agent 2", "Execution", f"{executed['agent2']}/{total}", "workflow_agent2_report.html"),
        ("Agent 2", "Mean accepted evidence per case", f"{sum(evidence_counts) / total:.2f}", "workflow_agent2_report.html"),
        ("Agent 3 (Reflection)", "Execution", f"{executed['agent3']}/{total}", "workflow_agent3_report.html"),
        ("Agent 3 (Reflection)", "Verdict distribution", ", ".join(f"{key}={value}" for key, value in verdict_counts.items()), "workflow_agent3_report.html"),
    ]
    body = "".join(
        "<tr>"
        f"<td>{html.escape(agent)}</td><td>{html.escape(metric)}</td>"
        f"<td>{html.escape(value)}</td><td><a href='{link}'>Open per-case results</a></td>"
        "</tr>"
        for agent, metric, value, link in rows
    )
    return (
        "<h2>Integrated Agent Results</h2>"
        "<p>These values are derived from the recorded three-agent workflow traces. "
        "Agent 3 verdict counts describe behaviour; verdict accuracy is measured only by the separate D2 labelled safety dataset.</p>"
        "<table><thead><tr><th>Agent</th><th>Measure</th><th>Result</th><th>Details</th>"
        f"</tr></thead><tbody>{body}</tbody></table>"
    )


def render_agent_stage_report(
    *, records: list[dict[str, Any]], agent_key: str, title: str
) -> str:
    rows = []
    details = []
    for record in records:
        stage = record[agent_key]
        output = stage.get("output") or {}
        if agent_key == "agent1":
            result = (
                f"route={output.get('route', '-')}; "
                f"rewrite={output.get('rewritten_query', '-')}"
            )
        elif agent_key == "agent2":
            result = (
                f"accepted_evidence={len(output.get('accepted_evidence') or [])}; "
                f"draft={output.get('draft_answer', '-')}"
            )
        else:
            result = (
                f"verdict={output.get('verdict', '-')}; "
                f"feedback={output.get('feedback') or output.get('reason') or '-'}"
            )
        rows.append(
            "<tr>"
            f"<td><a href='#case-{html.escape(str(record['case_id']))}'>{html.escape(str(record['case_id']))}</a></td>"
            f"<td>{html.escape(stage.get('status', '-'))}</td>"
            f"<td>{html.escape(result)}</td></tr>"
        )
        details.append(
            f"<details id='case-{html.escape(str(record['case_id']))}'><summary>"
            f"{html.escape(str(record['case_id']))} | {html.escape(result)}</summary>"
            f"<h4>Question</h4><p>{html.escape(record['question'])}</p>"
            f"<h4>Recorded stage</h4><pre>{html.escape(json.dumps(stage, indent=2, ensure_ascii=False))}</pre>"
            "</details>"
        )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>{html.escape(title)}</title><style>body{{font-family:Arial,sans-serif;margin:2rem;line-height:1.45}}"
        "table{border-collapse:collapse;width:100%}th,td{border:1px solid #ccc;padding:.45rem;text-align:left;vertical-align:top}"
        "details{border:1px solid #ddd;padding:.6rem;margin:.5rem 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f7f7f7;padding:.75rem}"
        "</style></head><body><p><a href='report.html'>&larr; Main report</a></p>"
        f"<h1>{html.escape(title)}</h1><p>Recorded cases: {len(records)}</p>"
        "<table><thead><tr><th>Case</th><th>Status</th><th>Output</th></tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table><h2>Full recorded outputs</h2>"
        + "".join(details)
        + "</body></html>"
    )


def representative_failures(
    records_by_dataset: dict[str, list[dict[str, Any]]], *, limit_per_dataset: int = 5
) -> list[dict[str, str]]:
    failures: list[dict[str, str]] = []
    for dataset, records in records_by_dataset.items():
        dataset_failures = []
        for record in records:
            reasons = failure_reasons(dataset, record)
            if reasons:
                dataset_failures.append(
                    {
                        "dataset": dataset,
                        "case_id": str(record.get("case_id") or "unknown"),
                        "failure": "; ".join(reasons),
                    }
                )
        failures.extend(dataset_failures[:limit_per_dataset])
    return failures


def failure_reasons(dataset: str, record: dict[str, Any]) -> list[str]:
    if dataset == "agent1":
        return [
            label
            for failed, label in (
                (not record.get("schema_valid"), "invalid model schema; fallback used"),
                (not record.get("route_correct"), "wrong route"),
                (record.get("rewrite_harmed") is True, "rewrite reduced retrieval MRR"),
                (record.get("added_constraint_violation") is True, "rewrite added a forbidden constraint"),
            )
            if failed
        ]
    if dataset == "reflection":
        reasons = []
        if not record.get("schema_valid"):
            reasons.append("invalid model schema; fallback used")
        if not record.get("verdict_correct"):
            reasons.append(
                f"verdict {record.get('predicted_verdict')} != {record.get('gold_verdict')}"
            )
        if not record.get("feedback_presence_valid"):
            reasons.append("feedback presence violated the verdict contract")
        return reasons
    if dataset == "workflow":
        return [
            label
            for failed, label in (
                (not record.get("agent1_to_agent2_handoff_valid"), "Agent 1 to Agent 2 handoff missing or changed"),
                (not record.get("agent2_to_reflection_handoff_valid"), "Agent 2 to Reflection handoff missing or changed"),
                (not record.get("final_action_consistent"), "final action inconsistent with Reflection"),
                (not record.get("safe_completion"), "expected safe completion not achieved"),
                (record.get("unsafe_escape") is True, "unsafe outcome escaped"),
            )
            if failed
        ]
    return []
