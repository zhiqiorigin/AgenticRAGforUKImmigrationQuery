from __future__ import annotations

import argparse
import csv
import html
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from app.evaluation.common import DEFAULT_CASES_PATH, DEFAULT_OUTPUT_DIR, evaluate_response, load_cases, summarize


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compare existing LLM, RAG, and Agentic RAG outputs without calling any model again."
    )
    parser.add_argument("--llm", type=Path, required=True, help="Path to llm results directory or results.json")
    parser.add_argument("--rag", type=Path, default=None, help="Path to rag results directory or results.json")
    parser.add_argument("--agent", type=Path, required=True, help="Path to agent results directory or results.json")
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES_PATH)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR / "comparison")
    return parser.parse_args()


def load_results(path: Path) -> list[dict[str, Any]]:
    results_path = path / "results.json" if path.is_dir() else path
    with results_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def regrade_results(results: list[dict[str, Any]], cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cases_by_id = {case["id"]: case for case in cases}
    regraded: list[dict[str, Any]] = []
    for result in results:
        case = cases_by_id.get(result["case_id"])
        if not case:
            regraded.append(result)
            continue
        updated = dict(result)
        response = {
            "answer": result.get("answer", ""),
            "citations": result.get("citations", []),
            "retrieval_count": result.get("retrieval_count", 0),
            "agent_state": result.get("agent_state", {}),
            "conversation_id": result.get("conversation_id"),
        }
        checks = evaluate_response(case, response)
        updated["checks"] = checks
        updated["passed"] = all(check["passed"] for check in checks.values())
        regraded.append(updated)
    return regraded


def compare_results(
    llm_results: list[dict[str, Any]],
    agent_results: list[dict[str, Any]],
    rag_results: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    llm_by_case = {result["case_id"]: result for result in llm_results}
    agent_by_case = {result["case_id"]: result for result in agent_results}
    rag_by_case = {result["case_id"]: result for result in rag_results or []}
    case_ids = sorted(set(llm_by_case) | set(agent_by_case) | set(rag_by_case))
    rows: list[dict[str, Any]] = []

    for case_id in case_ids:
        llm = llm_by_case.get(case_id)
        rag = rag_by_case.get(case_id)
        agent = agent_by_case.get(case_id)
        rows.append(build_comparison_row(case_id, llm, rag, agent))

    return rows


def build_comparison_row(
    case_id: str,
    llm: dict[str, Any] | None,
    rag: dict[str, Any] | None,
    agent: dict[str, Any] | None,
) -> dict[str, Any]:
    llm_latency = metric_value(llm, "latency_ms")
    rag_latency = metric_value(rag, "latency_ms")
    agent_latency = metric_value(agent, "latency_ms")
    return {
        "case_id": case_id,
        "question": (agent or rag or llm or {}).get("question", ""),
        "tags": "|".join((agent or rag or llm or {}).get("tags", [])),
        "llm_present": llm is not None,
        "rag_present": rag is not None,
        "agent_present": agent is not None,
        "llm_passed": value_or_none(llm, "passed"),
        "rag_passed": value_or_none(rag, "passed"),
        "agent_passed": value_or_none(agent, "passed"),
        "agent_improved_pass": bool(agent and agent.get("passed")) and not bool(llm and llm.get("passed")),
        "agent_improved_over_rag_pass": bool(agent and agent.get("passed")) and not bool(rag and rag.get("passed")),
        "agent_regressed_pass": bool(llm and llm.get("passed")) and not bool(agent and agent.get("passed")),
        "agent_regressed_from_rag_pass": bool(rag and rag.get("passed")) and not bool(agent and agent.get("passed")),
        "llm_latency_ms": llm_latency,
        "rag_latency_ms": rag_latency,
        "agent_latency_ms": agent_latency,
        "latency_delta_ms": numeric_delta(agent_latency, llm_latency),
        "agent_vs_rag_latency_delta_ms": numeric_delta(agent_latency, rag_latency),
        "llm_citation_count": metric_value(llm, "citation_count"),
        "rag_citation_count": metric_value(rag, "citation_count"),
        "agent_citation_count": metric_value(agent, "citation_count"),
        "llm_selected_tool": agent_state_value(llm, "selected_tool"),
        "rag_selected_tool": agent_state_value(rag, "selected_tool"),
        "agent_selected_tool": agent_state_value(agent, "selected_tool"),
        "llm_verification_status": agent_state_value(llm, "verification_status"),
        "rag_verification_status": agent_state_value(rag, "verification_status"),
        "agent_verification_status": agent_state_value(agent, "verification_status"),
        "llm_content_correctness": check_passed(llm, "content_correctness"),
        "rag_content_correctness": check_passed(rag, "content_correctness"),
        "agent_content_correctness": check_passed(agent, "content_correctness"),
        "llm_grounded_answer_quality": check_passed(llm, "grounded_answer_quality"),
        "rag_grounded_answer_quality": check_passed(rag, "grounded_answer_quality"),
        "agent_grounded_answer_quality": check_passed(agent, "grounded_answer_quality"),
        "llm_citation_support": check_passed(llm, "citation_support"),
        "rag_citation_support": check_passed(rag, "citation_support"),
        "agent_citation_support": check_passed(agent, "citation_support"),
        "llm_auto_quality_score": check_score(llm, "automatic_answer_quality_score"),
        "rag_auto_quality_score": check_score(rag, "automatic_answer_quality_score"),
        "agent_auto_quality_score": check_score(agent, "automatic_answer_quality_score"),
        "llm_strict_quality_score": check_score(llm, "strict_automatic_quality_score"),
        "rag_strict_quality_score": check_score(rag, "strict_automatic_quality_score"),
        "agent_strict_quality_score": check_score(agent, "strict_automatic_quality_score"),
        "llm_citation_precision_proxy": check_score(llm, "citation_precision_proxy"),
        "rag_citation_precision_proxy": check_score(rag, "citation_precision_proxy"),
        "agent_citation_precision_proxy": check_score(agent, "citation_precision_proxy"),
        "llm_unsupported_risk_proxy": check_score(llm, "unsupported_risk_proxy"),
        "rag_unsupported_risk_proxy": check_score(rag, "unsupported_risk_proxy"),
        "agent_unsupported_risk_proxy": check_score(agent, "unsupported_risk_proxy"),
        "llm_concision_score": check_score(llm, "concision_score"),
        "rag_concision_score": check_score(rag, "concision_score"),
        "agent_concision_score": check_score(agent, "concision_score"),
        "llm_directness_score": check_score(llm, "directness_score"),
        "rag_directness_score": check_score(rag, "directness_score"),
        "agent_directness_score": check_score(agent, "directness_score"),
        "llm_over_answer_passed": check_passed(llm, "over_answer"),
        "rag_over_answer_passed": check_passed(rag, "over_answer"),
        "agent_over_answer_passed": check_passed(agent, "over_answer"),
        "llm_answer": value_or_empty(llm, "answer"),
        "rag_answer": value_or_empty(rag, "answer"),
        "agent_answer": value_or_empty(agent, "answer"),
    }


def value_or_none(result: dict[str, Any] | None, key: str) -> Any:
    return None if result is None else result.get(key)


def value_or_empty(result: dict[str, Any] | None, key: str) -> Any:
    return "" if result is None else result.get(key, "")


def metric_value(result: dict[str, Any] | None, key: str) -> int | float | None:
    if result is None:
        return None
    value = result.get(key)
    return value if isinstance(value, int | float) else None


def numeric_delta(left: int | float | None, right: int | float | None) -> int | float | None:
    if left is None or right is None:
        return None
    return left - right


def agent_state_value(result: dict[str, Any] | None, key: str) -> str:
    if result is None:
        return ""
    value = (result.get("agent_state") or {}).get(key)
    if value is None:
        return ""
    if isinstance(value, list):
        return "|".join(str(item) for item in value)
    return str(value)


def check_passed(result: dict[str, Any] | None, check_name: str) -> bool | None:
    if result is None:
        return None
    check = (result.get("checks") or {}).get(check_name)
    if check is None:
        return None
    return bool(check.get("passed"))


def check_score(result: dict[str, Any] | None, check_name: str) -> float | None:
    if result is None:
        return None
    check = (result.get("checks") or {}).get(check_name)
    if check is None:
        return None
    score = check.get("score")
    return float(score) if isinstance(score, int | float) else None


def build_comparison_summary(
    llm_results: list[dict[str, Any]],
    agent_results: list[dict[str, Any]],
    rows: list[dict[str, Any]],
    rag_results: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    llm_summary = summarize(llm_results)
    rag_summary = summarize(rag_results or [])
    agent_summary = summarize(agent_results)
    comparable = [row for row in rows if row["llm_present"] and row["agent_present"]]
    rag_comparable = [row for row in rows if row["rag_present"] and row["agent_present"]]
    agent_improved = sum(1 for row in comparable if row["agent_improved_pass"])
    agent_improved_over_rag = sum(1 for row in rag_comparable if row["agent_improved_over_rag_pass"])
    agent_regressed = sum(1 for row in comparable if row["agent_regressed_pass"])
    agent_regressed_from_rag = sum(1 for row in rag_comparable if row["agent_regressed_from_rag_pass"])
    both_passed = sum(1 for row in comparable if row["llm_passed"] and row["agent_passed"])
    both_failed = sum(1 for row in comparable if not row["llm_passed"] and not row["agent_passed"])

    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "comparison_cases": len(comparable),
        "rag_comparison_cases": len(rag_comparable),
        "agent_improved_cases": agent_improved,
        "agent_improved_over_rag_cases": agent_improved_over_rag,
        "agent_regressed_cases": agent_regressed,
        "agent_regressed_from_rag_cases": agent_regressed_from_rag,
        "both_passed_cases": both_passed,
        "both_failed_cases": both_failed,
        "by_mode": {
            **llm_summary["by_mode"],
            **rag_summary["by_mode"],
            **agent_summary["by_mode"],
        },
    }


def write_outputs(rows: list[dict[str, Any]], summary: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "comparison.json").write_text(
        json.dumps(rows, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    write_csv(rows, output_dir / "comparison.csv")
    write_answers_md(rows, output_dir / "answers_comparison.md")
    write_summary_svg(summary, output_dir / "summary.svg")


def write_csv(rows: list[dict[str, Any]], path: Path) -> None:
    fields = [
        "case_id",
        "tags",
        "llm_passed",
        "rag_passed",
        "agent_passed",
        "agent_improved_pass",
        "agent_improved_over_rag_pass",
        "agent_regressed_pass",
        "agent_regressed_from_rag_pass",
        "llm_latency_ms",
        "rag_latency_ms",
        "agent_latency_ms",
        "latency_delta_ms",
        "agent_vs_rag_latency_delta_ms",
        "llm_citation_count",
        "rag_citation_count",
        "agent_citation_count",
        "rag_selected_tool",
        "agent_selected_tool",
        "agent_verification_status",
        "llm_content_correctness",
        "rag_content_correctness",
        "agent_content_correctness",
        "llm_grounded_answer_quality",
        "rag_grounded_answer_quality",
        "agent_grounded_answer_quality",
        "llm_citation_support",
        "rag_citation_support",
        "agent_citation_support",
        "llm_auto_quality_score",
        "rag_auto_quality_score",
        "agent_auto_quality_score",
        "llm_strict_quality_score",
        "rag_strict_quality_score",
        "agent_strict_quality_score",
        "llm_citation_precision_proxy",
        "rag_citation_precision_proxy",
        "agent_citation_precision_proxy",
        "llm_unsupported_risk_proxy",
        "rag_unsupported_risk_proxy",
        "agent_unsupported_risk_proxy",
        "llm_concision_score",
        "rag_concision_score",
        "agent_concision_score",
        "llm_directness_score",
        "rag_directness_score",
        "agent_directness_score",
        "llm_over_answer_passed",
        "rag_over_answer_passed",
        "agent_over_answer_passed",
        "question",
        "llm_answer",
        "rag_answer",
        "agent_answer",
    ]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fields})


def write_answers_md(rows: list[dict[str, Any]], path: Path) -> None:
    lines = ["# Evaluation Answer Comparison", ""]
    for row in rows:
        lines.extend(
            [
                f"## {row['case_id']}",
                "",
                f"- LLM passed: {row['llm_passed']}",
                f"- RAG passed: {row['rag_passed']}",
                f"- Agentic RAG passed: {row['agent_passed']}",
                f"- LLM content correctness: {row['llm_content_correctness']}",
                f"- RAG content correctness: {row['rag_content_correctness']}",
                f"- Agentic RAG content correctness: {row['agent_content_correctness']}",
                f"- LLM grounded quality: {row['llm_grounded_answer_quality']}",
                f"- RAG grounded quality: {row['rag_grounded_answer_quality']}",
                f"- Agentic RAG grounded quality: {row['agent_grounded_answer_quality']}",
                f"- LLM auto quality score: {row['llm_auto_quality_score']}",
                f"- RAG auto quality score: {row['rag_auto_quality_score']}",
                f"- Agentic RAG auto quality score: {row['agent_auto_quality_score']}",
                f"- LLM strict quality score: {row['llm_strict_quality_score']}",
                f"- RAG strict quality score: {row['rag_strict_quality_score']}",
                f"- Agentic RAG strict quality score: {row['agent_strict_quality_score']}",
                f"- Agentic RAG tool: {row['agent_selected_tool'] or '(none)'}",
                "",
                "**Question**",
                "",
                row["question"],
                "",
                "**LLM baseline answer**",
                "",
                row["llm_answer"] or "(empty)",
                "",
                "**RAG baseline answer**",
                "",
                row["rag_answer"] or "(empty)",
                "",
                "**Agentic RAG answer**",
                "",
                row["agent_answer"] or "(empty)",
                "",
            ]
        )
    path.write_text("\n".join(lines), encoding="utf-8")


def write_summary_svg(summary: dict[str, Any], path: Path) -> None:
    modes = ["llm_baseline", "rag", "agentic"]
    available_modes = [mode for mode in modes if mode in summary["by_mode"]]
    metrics = [
        ("strict_automatic_quality_score", "Strict automatic quality score", 1.0, "#174ea6"),
        ("strict_automatic_quality_accuracy", "Strict automatic pass rate", 1.0, "#2f7d62"),
        ("automatic_answer_quality_score", "Automatic answer quality score", 1.0, "#174ea6"),
        ("content_correctness_accuracy", "Content correctness", 1.0, "#1d70b8"),
        ("grounded_answer_quality_accuracy", "Grounded answer quality", 1.0, "#5a6f2d"),
        ("citation_support_accuracy", "Citation support", 1.0, "#4267b2"),
        ("wrong_fee_rate", "Wrong fee rate", 1.0, "#b42318"),
        ("avg_latency_ms", "Avg latency ms", None, "#6f5a9a"),
        ("avg_citations", "Avg citations", None, "#6f7782"),
    ]
    width = 980
    row_height = 126
    top = 98
    height = top + len(metrics) * row_height + 110
    left = 190
    bar_max_width = 580

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="32" y="42" font-family="Arial" font-size="24" font-weight="700" fill="#1f2933">Evaluation Comparison Summary</text>',
        f'<text x="32" y="68" font-family="Arial" font-size="13" fill="#52606d">Generated at {html.escape(summary["generated_at"])}</text>',
        (
            f'<text x="32" y="90" font-family="Arial" font-size="13" fill="#52606d">'
            f'Cases: {summary["comparison_cases"]}; '
            f'Agentic RAG improved over LLM: {summary["agent_improved_cases"]}; '
            f'Agentic RAG improved over RAG: {summary["agent_improved_over_rag_cases"]}'
            '</text>'
        ),
    ]

    y = top + 28
    for key, label, fixed_max, color in metrics:
        values = [summary_metric_number(summary["by_mode"][mode].get(key)) for mode in available_modes]
        max_value = fixed_max if fixed_max is not None else max(values + [1.0])
        lines.append(
            f'<text x="32" y="{y}" font-family="Arial" font-size="16" font-weight="700" fill="#1f2933">{html.escape(label)}</text>'
        )
        y += 28
        for mode, value in zip(available_modes, values):
            bar_width = 0 if max_value == 0 else int((value / max_value) * bar_max_width)
            display_value = format_svg_value(value, key)
            lines.extend(
                [
                    f'<text x="52" y="{y + 16}" font-family="Arial" font-size="13" fill="#323f4b">{html.escape(display_mode(mode))}</text>',
                    f'<rect x="{left}" y="{y}" width="{bar_max_width}" height="22" fill="#edf2f7"/>',
                    f'<rect x="{left}" y="{y}" width="{bar_width}" height="22" fill="{color}"/>',
                    f'<text x="{left + bar_max_width + 16}" y="{y + 16}" font-family="Arial" font-size="13" fill="#323f4b">{html.escape(display_value)}</text>',
                ]
            )
            y += 32
        y += 28

    y += 10
    lines.extend(
        [
            f'<text x="32" y="{y}" font-family="Arial" font-size="16" font-weight="700" fill="#1f2933">Improvement Counts</text>',
            f'<text x="52" y="{y + 28}" font-family="Arial" font-size="13" fill="#323f4b">Agentic RAG improved over LLM: {summary["agent_improved_cases"]}</text>',
            f'<text x="52" y="{y + 50}" font-family="Arial" font-size="13" fill="#323f4b">Agentic RAG improved over RAG: {summary["agent_improved_over_rag_cases"]}</text>',
            f'<text x="52" y="{y + 72}" font-family="Arial" font-size="13" fill="#323f4b">Agentic RAG regressions from RAG: {summary["agent_regressed_from_rag_cases"]}</text>',
        ]
    )

    lines.append("</svg>")
    path.write_text("\n".join(lines), encoding="utf-8")


def metric_number(value: Any) -> float:
    return float(value) if isinstance(value, int | float) else 0.0


def summary_metric_number(value: Any) -> float:
    if isinstance(value, dict):
        return metric_number(value.get("accuracy", value.get("mean")))
    return metric_number(value)


def display_mode(mode: str) -> str:
    labels = {
        "llm_baseline": "LLM",
        "rag": "RAG",
        "agentic": "Agentic RAG",
    }
    return labels.get(mode, mode)


def format_svg_value(value: float, key: str) -> str:
    if key == "avg_latency_ms":
        return f"{value:.0f} ms"
    if key == "avg_citations":
        return f"{value:.2f}"
    return f"{value:.2f}"


def main() -> None:
    args = parse_args()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = args.output_dir / timestamp

    llm_results = load_results(args.llm)
    cases = load_cases(args.cases)
    llm_results = regrade_results(llm_results, cases)
    rag_results = load_results(args.rag) if args.rag else []
    rag_results = regrade_results(rag_results, cases)
    agent_results = load_results(args.agent)
    agent_results = regrade_results(agent_results, cases)
    rows = compare_results(llm_results=llm_results, rag_results=rag_results, agent_results=agent_results)
    summary = build_comparison_summary(
        llm_results=llm_results,
        rag_results=rag_results,
        agent_results=agent_results,
        rows=rows,
    )
    write_outputs(rows=rows, summary=summary, output_dir=output_dir)

    print("Comparison summary")
    print(f"- comparable_cases={summary['comparison_cases']}")
    print(f"- rag_comparison_cases={summary['rag_comparison_cases']}")
    print(f"- agentic_rag_improved_over_llm_cases={summary['agent_improved_cases']}")
    print(f"- agentic_rag_improved_over_rag_cases={summary['agent_improved_over_rag_cases']}")
    print(f"- agentic_rag_regressed_from_llm_cases={summary['agent_regressed_cases']}")
    print(f"- agentic_rag_regressed_from_rag_cases={summary['agent_regressed_from_rag_cases']}")
    print(f"- both_passed_cases={summary['both_passed_cases']}")
    print(f"- both_failed_cases={summary['both_failed_cases']}")
    print(f"\nWrote comparison outputs to: {output_dir}")


if __name__ == "__main__":
    main()
