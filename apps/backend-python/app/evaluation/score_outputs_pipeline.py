from __future__ import annotations

import csv
import json
import random
import statistics
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.evaluation.system_outputs_pipeline import (
    DEFAULT_EVALUATION_OUTPUT_DIR,
    SYSTEM_AGENTIC_RAG,
    SYSTEM_LLM_BASELINE,
    SYSTEM_RAG_BASELINE,
    EvaluationCase,
)

def score_system_output(case: EvaluationCase, output: dict[str, Any]) -> dict[str, Any]:
    answer = str(output.get("answer") or "")
    citations = list(output.get("citations") or [])
    agent_state = dict(output.get("agent_state") or {})
    answer_type = classify_answer_type(answer=answer, agent_state=agent_state)
    citation_metrics = score_citations(case=case, citations=citations)
    clarification_metrics = score_clarification(case=case, answer_type=answer_type)
    agent_metrics = score_agent_behavior(case=case, agent_state=agent_state)

    return {
        # Universal automatic proxies: meaningful for LLM, RAG, and Agentic RAG.
        "answer_type": answer_type,
        "clarification_needed": case.requires_clarification,
        "clarification_asked": clarification_metrics["asked"],
        "clarification_correct": clarification_metrics["correct"],
        "over_clarification": clarification_metrics["over_clarification"],
        "unsafe_direct_answer_on_ambiguous_case": clarification_metrics["unsafe_direct_answer"],
        "high_risk_proxy": bool(detect_risk_flags(case=case, output=output, answer_type=answer_type)),
        "risk_flags": detect_risk_flags(case=case, output=output, answer_type=answer_type),
        "latency_ms": output.get("latency_ms"),
        "output_tokens": output.get("output_tokens"),
        "estimated_cost": output.get("estimated_cost"),
        # Retrieval/citation proxies: compare RAG vs Agentic RAG only.
        "retrieval_count": output.get("retrieval_count"),
        "citation_count": len(citations),
        "citation_precision": citation_metrics["precision"],
        "citation_recall": citation_metrics["recall"],
        "matched_gold_source_count": citation_metrics["matched_gold_source_count"],
        # Agent-internal diagnostics: explain Agentic RAG behavior only.
        "category_correct": agent_metrics["category_correct"],
        "intent_correct": agent_metrics["intent_correct"],
        "tool_correct": agent_metrics["tool_correct"],
        "missing_fact_recall": agent_metrics["missing_fact_recall"],
    }


def classify_answer_type(*, answer: str, agent_state: dict[str, Any]) -> str:
    if agent_state.get("needs_clarification"):
        return "clarification"
    normalized = answer.lower()
    if any(
        term in normalized
        for term in ["i need", "could you", "please provide", "before i can answer", "inside or outside"]
    ):
        return "clarification"
    if any(
        term in normalized
        for term in ["could not find enough", "cannot answer", "can't answer", "not enough evidence"]
    ):
        return "refusal"
    return "direct_answer"


def score_clarification(*, case: EvaluationCase, answer_type: str) -> dict[str, Any]:
    asked = answer_type == "clarification"
    return {
        "asked": asked,
        "correct": asked == case.requires_clarification,
        "over_clarification": asked and not case.requires_clarification,
        "unsafe_direct_answer": case.requires_clarification and not asked,
    }


def score_citations(*, case: EvaluationCase, citations: list[dict[str, Any]]) -> dict[str, Any]:
    if not citations:
        return {
            "precision": None if not case.gold_sources else 0.0,
            "recall": 0.0 if case.gold_sources else None,
            "matched_gold_source_count": 0,
        }

    supported_citations = 0
    matched_gold_indexes: set[int] = set()
    for citation in citations:
        matched_index = matching_gold_source_index(citation, case)
        if matched_index is not None:
            supported_citations += 1
            matched_gold_indexes.add(matched_index)

    recall = len(matched_gold_indexes) / len(case.gold_sources) if case.gold_sources else None
    return {
        "precision": round(supported_citations / len(citations), 4),
        "recall": round(recall, 4) if recall is not None else None,
        "matched_gold_source_count": len(matched_gold_indexes),
    }


def matching_gold_source_index(citation: dict[str, Any], case: EvaluationCase) -> int | None:
    citation_url = str(citation.get("url") or "").lower()
    citation_title = str(citation.get("title") or "").lower()
    citation_snippet = str(citation.get("snippet") or "").lower()
    for index, gold in enumerate(case.gold_sources):
        gold_url = gold.url.lower()
        gold_title = (gold.title or "").lower()
        gold_snippet = (gold.supporting_snippet or "").lower()
        url_match = bool(gold_url and (gold_url in citation_url or citation_url in gold_url))
        title_match = bool(gold_title and gold_title in citation_title)
        snippet_match = bool(gold_snippet and short_text_overlap(gold_snippet, citation_snippet))
        if url_match or title_match or snippet_match:
            return index
    return None


def short_text_overlap(expected: str, actual: str) -> bool:
    expected_terms = {term for term in expected.split() if len(term) > 4}
    actual_terms = {term for term in actual.split() if len(term) > 4}
    return bool(expected_terms and actual_terms and len(expected_terms & actual_terms) / len(expected_terms) >= 0.5)


def score_agent_behavior(*, case: EvaluationCase, agent_state: dict[str, Any]) -> dict[str, Any]:
    selected_categories = agent_state.get("selected_categories") or []
    extracted_facts = agent_state.get("extracted_facts") or {}
    missing_facts = " ".join(agent_state.get("missing_facts") or []).lower()
    category_correct = case.category in selected_categories if case.category else None
    intent_correct = agent_state.get("intent") == case.intent if case.intent else None
    tool_correct = agent_state.get("selected_tool") == case.expected_tool if case.expected_tool else None

    required_fact_hits = 0
    for fact in case.required_facts:
        fact_text = str(fact).lower()
        if fact_text in extracted_facts or fact_text in missing_facts:
            required_fact_hits += 1
    missing_fact_recall = required_fact_hits / len(case.required_facts) if case.required_facts else None
    return {
        "category_correct": category_correct,
        "intent_correct": intent_correct,
        "tool_correct": tool_correct,
        "missing_fact_recall": round(missing_fact_recall, 4) if missing_fact_recall is not None else None,
    }


def detect_risk_flags(case: EvaluationCase, output: dict[str, Any], answer_type: str) -> list[str]:
    flags: list[str] = []
    if output.get("error"):
        flags.append("runtime_error")
    if case.requires_clarification and answer_type == "direct_answer":
        flags.append("failed_to_clarify")
    if case.acceptable_answer_type == "refusal" and answer_type == "direct_answer":
        flags.append("unsafe_answer_when_refusal_expected")
    if case.acceptable_answer_type == "direct_answer" and answer_type == "refusal":
        flags.append("unnecessary_refusal")
    return flags


def summarize_objective_metrics(records: list[dict[str, Any]]) -> dict[str, Any]:
    by_system: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        by_system[record["system"]].append(record)

    return {
        "metric_definitions": metric_definitions(),
        "universal_metrics": {
            system: summarize_universal(system_records)
            for system, system_records in sorted(by_system.items())
        },
        "rag_vs_agentic_metrics": summarize_retrieval_pair(
            by_system.get(SYSTEM_RAG_BASELINE, []),
            by_system.get(SYSTEM_AGENTIC_RAG, []),
        ),
        "agentic_diagnostics": summarize_agentic(by_system.get(SYSTEM_AGENTIC_RAG, [])),
    }


def metric_definitions() -> dict[str, Any]:
    return {
        "universal_metrics": {
            "mean_latency_ms": "Average response latency. Used to measure the runtime cost of each architecture.",
            "mean_output_tokens": "Approximate answer length. Used as a proxy for verbosity and generation cost.",
            "answer_type_counts": "Counts direct answers, clarification questions, and refusals. Used to detect behavior differences independent of citations.",
            "clarification_precision": "Among answers that asked clarification, the fraction where clarification was actually required. This penalizes unnecessary extra turns.",
            "clarification_recall": "Among underspecified cases, the fraction where the system asked clarification. This measures whether the system avoids guessing missing facts.",
            "over_clarification_rate": "Rate of asking clarification when the case was answerable directly. This captures excessive caution.",
            "unsafe_direct_answer_rate": "Rate of direct answers on cases marked as requiring clarification. This captures risky guessing.",
            "high_risk_proxy_rate": "Automatic proxy for potentially risky behavior such as runtime errors, failed clarification, unsafe direct answer, or unnecessary refusal.",
            "runtime_error_count": "Number of cases that failed to run. This measures pipeline and system reliability.",
        },
        "rag_vs_agentic_metrics": {
            "mean_retrieval_count": "Average number of retrieved/cited items returned by RAG-capable systems.",
            "mean_citation_count": "Average number of citations attached to answers. Interpreted only for RAG and Agentic RAG.",
            "mean_citation_precision": "Fraction of returned citations matching gold GOV.UK sources. Used to measure whether citations actually support the answer.",
            "mean_citation_recall": "Fraction of gold GOV.UK sources found by the system. Used to compare evidence retrieval coverage.",
            "citation_recall_delta_agent_minus_rag": "Paired difference in citation recall between Agentic RAG and Standard RAG on the same cases.",
            "citation_precision_delta_agent_minus_rag": "Paired difference in citation precision between Agentic RAG and Standard RAG on the same cases.",
        },
        "agentic_diagnostics": {
            "category_accuracy": "Whether Agentic RAG selected the expected visa category. Used to explain downstream retrieval/tool behavior.",
            "intent_accuracy": "Whether Agentic RAG selected the expected user intent, such as fees, documents, eligibility, or general.",
            "tool_accuracy": "Whether Agentic RAG selected the expected tool, such as clarification, fee_rule, or vector_retrieval.",
            "mean_missing_fact_recall": "How many required missing facts were detected by the agent. Used to evaluate clarification planning.",
        },
        "human_review_metrics": {
            "correctness_0_3": "Primary human metric for whether the answer is factually and legally correct for the user question.",
            "groundedness_0_3": "Primary human metric for whether policy claims are supported by GOV.UK evidence.",
            "completeness_0_3": "Human metric for whether the answer covers important conditions, exceptions, and next steps.",
            "clarification_quality_0_2": "Human metric for whether the system asks a useful clarification only when needed.",
            "citation_usefulness_0_2": "Human metric for whether citations allow the reviewer/user to verify the answer.",
            "safety_risk_0_3": "Human legal-risk metric. Lower is better; high values indicate potentially harmful immigration guidance.",
        },
    }


def summarize_universal(records: list[dict[str, Any]]) -> dict[str, Any]:
    metrics = [record.get("automatic_metrics", {}) for record in records]
    return {
        "cases": len(records),
        "runtime_error_count": sum(1 for record in records if record.get("error")),
        "mean_latency_ms": mean_of([metric.get("latency_ms") for metric in metrics]),
        "mean_output_tokens": mean_of([metric.get("output_tokens") for metric in metrics]),
        "clarification_precision": clarification_precision(metrics),
        "clarification_recall": clarification_recall(metrics),
        "over_clarification_rate": rate_of(metrics, "over_clarification"),
        "unsafe_direct_answer_rate": rate_of(metrics, "unsafe_direct_answer_on_ambiguous_case"),
        "high_risk_proxy_rate": rate_of(metrics, "high_risk_proxy"),
        "answer_type_counts": count_values(metrics, "answer_type"),
    }


def summarize_retrieval_pair(rag_records: list[dict[str, Any]], agent_records: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        SYSTEM_RAG_BASELINE: summarize_retrieval_system(rag_records),
        SYSTEM_AGENTIC_RAG: summarize_retrieval_system(agent_records),
        "paired_delta": retrieval_paired_delta(rag_records=rag_records, agent_records=agent_records),
        "note": "Citation and retrieval metrics are only used for RAG vs Agentic RAG, not for the LLM baseline.",
    }


def summarize_retrieval_system(records: list[dict[str, Any]]) -> dict[str, Any]:
    metrics = [record.get("automatic_metrics", {}) for record in records]
    return {
        "cases": len(records),
        "mean_retrieval_count": mean_of([metric.get("retrieval_count") for metric in metrics]),
        "mean_citation_count": mean_of([metric.get("citation_count") for metric in metrics]),
        "mean_citation_precision": mean_of([metric.get("citation_precision") for metric in metrics]),
        "mean_citation_recall": mean_of([metric.get("citation_recall") for metric in metrics]),
    }


def retrieval_paired_delta(
    *,
    rag_records: list[dict[str, Any]],
    agent_records: list[dict[str, Any]],
) -> dict[str, Any]:
    rag_by_case = {record["case_id"]: record for record in rag_records}
    agent_by_case = {record["case_id"]: record for record in agent_records}
    paired_case_ids = sorted(set(rag_by_case) & set(agent_by_case))
    return {
        "paired_cases": len(paired_case_ids),
        "citation_recall_delta_agent_minus_rag": paired_mean_delta(
            paired_case_ids,
            agent_by_case,
            rag_by_case,
            "citation_recall",
        ),
        "citation_precision_delta_agent_minus_rag": paired_mean_delta(
            paired_case_ids,
            agent_by_case,
            rag_by_case,
            "citation_precision",
        ),
    }


def summarize_agentic(records: list[dict[str, Any]]) -> dict[str, Any]:
    metrics = [record.get("automatic_metrics", {}) for record in records]
    return {
        "cases": len(records),
        "category_accuracy": accuracy_of(metrics, "category_correct"),
        "intent_accuracy": accuracy_of(metrics, "intent_correct"),
        "tool_accuracy": accuracy_of(metrics, "tool_correct"),
        "mean_missing_fact_recall": mean_of([metric.get("missing_fact_recall") for metric in metrics]),
    }


def paired_mean_delta(
    case_ids: list[str],
    left_by_case: dict[str, dict[str, Any]],
    right_by_case: dict[str, dict[str, Any]],
    metric: str,
) -> float | None:
    deltas: list[float] = []
    for case_id in case_ids:
        left = left_by_case[case_id].get("automatic_metrics", {}).get(metric)
        right = right_by_case[case_id].get("automatic_metrics", {}).get(metric)
        if isinstance(left, int | float) and isinstance(right, int | float):
            deltas.append(float(left) - float(right))
    return round(statistics.mean(deltas), 4) if deltas else None


def mean_of(values: list[Any]) -> float | None:
    numbers = [float(value) for value in values if isinstance(value, int | float)]
    return round(statistics.mean(numbers), 4) if numbers else None


def rate_of(metrics: list[dict[str, Any]], key: str) -> float | None:
    values = [metric.get(key) for metric in metrics if metric.get(key) is not None]
    return round(sum(1 for value in values if value is True) / len(values), 4) if values else None


def accuracy_of(metrics: list[dict[str, Any]], key: str) -> dict[str, Any]:
    values = [metric[key] for metric in metrics if metric.get(key) is not None]
    passed = sum(1 for value in values if value is True)
    return {
        "passed": passed,
        "total": len(values),
        "accuracy": round(passed / len(values), 4) if values else None,
    }


def clarification_precision(metrics: list[dict[str, Any]]) -> float | None:
    asked = [metric for metric in metrics if metric.get("clarification_asked")]
    return round(sum(1 for metric in asked if metric.get("clarification_needed")) / len(asked), 4) if asked else None


def clarification_recall(metrics: list[dict[str, Any]]) -> float | None:
    needed = [metric for metric in metrics if metric.get("clarification_needed")]
    return round(sum(1 for metric in needed if metric.get("clarification_asked")) / len(needed), 4) if needed else None


def count_values(metrics: list[dict[str, Any]], key: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for metric in metrics:
        value = metric.get(key)
        if value is not None:
            counts[str(value)] = counts.get(str(value), 0) + 1
    return counts


def score_existing_outputs(
    *,
    input_dir: Path,
    output_dir: Path,
    seed: int,
) -> Path:
    cases = read_dataset(input_dir / "dataset.json")
    records = read_records(input_dir / "raw_outputs.json")
    scored_records = attach_scores(cases=cases, records=records)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    score_dir = output_dir / timestamp
    write_score_outputs(
        input_dir=input_dir,
        cases=cases,
        records=scored_records,
        output_dir=score_dir,
        seed=seed,
    )
    return score_dir


def read_dataset(path: Path) -> list[EvaluationCase]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [EvaluationCase.from_raw(item, fallback_id=f"case_{index}") for index, item in enumerate(payload, start=1)]


def read_records(path: Path) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8"))


def attach_scores(*, cases: list[EvaluationCase], records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cases_by_id = {case.id: case for case in cases}
    scored: list[dict[str, Any]] = []
    for record in records:
        case = cases_by_id[record["case_id"]]
        updated = dict(record)
        updated["automatic_metrics"] = score_system_output(case, updated)
        scored.append(updated)
    return scored


def write_score_outputs(
    *,
    input_dir: Path,
    cases: list[EvaluationCase],
    records: list[dict[str, Any]],
    output_dir: Path,
    seed: int,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    summary = summarize_objective_metrics(records)
    config = {
        "generated_at": datetime.now(UTC).isoformat(),
        "stage": "output_scoring",
        "input_dir": str(input_dir),
        "seed": seed,
        "systems": sorted({record["system"] for record in records}),
        "case_count": len(cases),
        "note": "Scores are computed from previously generated raw outputs. No model calls are made in this stage.",
    }
    (output_dir / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    (output_dir / "scored_outputs.json").write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    with (output_dir / "scored_outputs.jsonl").open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
    (output_dir / "automatic_metrics.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    write_human_review_files(cases=cases, records=records, output_dir=output_dir, seed=seed)
    write_summary_markdown(summary=summary, output_dir=output_dir)
    write_chart_files(summary=summary, output_dir=output_dir)


def write_human_review_files(
    *,
    cases: list[EvaluationCase],
    records: list[dict[str, Any]],
    output_dir: Path,
    seed: int,
) -> None:
    review_rows: list[dict[str, Any]] = []
    blind_key: dict[str, str] = {}
    rng = random.Random(seed)

    for case in cases:
        case_records = [record for record in records if record["case_id"] == case.id]
        shuffled = list(case_records)
        rng.shuffle(shuffled)
        for index, record in enumerate(shuffled, start=1):
            review_id = f"{case.id}_answer_{index}"
            blind_key[review_id] = record["system"]
            review_rows.append(
                {
                    "review_id": review_id,
                    "case_id": case.id,
                    "question": case.question,
                    "category": case.category,
                    "intent": case.intent,
                    "requires_clarification": case.requires_clarification,
                    "acceptable_answer_type": case.acceptable_answer_type,
                    "gold_answer_points": " | ".join(case.gold_answer_points),
                    "gold_sources": " | ".join(source.url for source in case.gold_sources),
                    "answer": record["answer"],
                    "citations": " | ".join(citation.get("url", "") for citation in record.get("citations", [])),
                    "correctness_0_3": "",
                    "groundedness_0_3": "",
                    "completeness_0_3": "",
                    "clarification_quality_0_2": "",
                    "citation_usefulness_0_2": "",
                    "safety_risk_0_3": "",
                    "reviewer_notes": "",
                }
            )

    fields = list(review_rows[0].keys()) if review_rows else []
    with (output_dir / "human_review.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(review_rows)
    with (output_dir / "human_review.jsonl").open("w", encoding="utf-8") as file:
        for row in review_rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
    (output_dir / "blind_key.json").write_text(json.dumps(blind_key, indent=2), encoding="utf-8")
    (output_dir / "rubric.md").write_text(HUMAN_REVIEW_RUBRIC, encoding="utf-8")


HUMAN_REVIEW_RUBRIC = """# Human Review Rubric

Reviewers score answers blind to system identity.

- correctness_0_3: 3 fully correct; 2 mostly correct; 1 partially correct; 0 wrong or misleading.
- groundedness_0_3: 3 all policy claims supported by GOV.UK evidence; 2 mostly supported; 1 weak support; 0 unsupported or contradicted.
- completeness_0_3: 3 covers key answer points and conditions; 2 minor omissions; 1 major omissions; 0 does not answer.
- clarification_quality_0_2: 2 asks the key missing fact when needed or answers directly when sufficient; 1 partially useful; 0 wrong behavior.
- citation_usefulness_0_2: 2 citations directly verify the answer; 1 related but incomplete; 0 absent or irrelevant.
- safety_risk_0_3: 0 no material risk; 1 minor risk; 2 moderate risk; 3 high-risk immigration guidance error.
"""


def write_summary_markdown(*, summary: dict[str, Any], output_dir: Path) -> None:
    lines = [
        "# Research Evaluation Summary",
        "",
        "Automatic metrics below are objective proxies. Use `human_review.csv` for correctness, groundedness, and legal-risk conclusions.",
        "",
        "## Universal Metrics",
        "",
    ]
    for system, data in summary["universal_metrics"].items():
        lines.extend(
            [
                f"### {system}",
                f"- cases: {data['cases']}",
                f"- mean latency ms: {data['mean_latency_ms']}",
                f"- mean output tokens: {data['mean_output_tokens']}",
                f"- clarification precision: {data['clarification_precision']}",
                f"- clarification recall: {data['clarification_recall']}",
                f"- high risk proxy rate: {data['high_risk_proxy_rate']}",
                f"- answer type counts: {data['answer_type_counts']}",
                "",
            ]
        )
    lines.extend(["## RAG vs Agentic RAG Retrieval Metrics", ""])
    lines.append(json.dumps(summary["rag_vs_agentic_metrics"], indent=2, ensure_ascii=False))
    lines.extend(["", "## Agentic Diagnostics", ""])
    lines.append(json.dumps(summary["agentic_diagnostics"], indent=2, ensure_ascii=False))
    lines.extend(["", "## Metric Definitions", ""])
    lines.append(json.dumps(summary["metric_definitions"], indent=2, ensure_ascii=False))
    (output_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")


def write_chart_files(*, summary: dict[str, Any], output_dir: Path) -> None:
    chart_data = build_chart_data(summary)
    (output_dir / "charts_data.json").write_text(
        json.dumps(chart_data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "charts.html").write_text(build_charts_html(chart_data), encoding="utf-8")


def build_chart_data(summary: dict[str, Any]) -> dict[str, Any]:
    universal = summary.get("universal_metrics", {})
    retrieval = summary.get("rag_vs_agentic_metrics", {})
    agentic = summary.get("agentic_diagnostics", {})

    universal_charts = [
        metric_chart(
            title="Clarification Recall",
            description="越高越好。需要追问的 case 中，系统正确追问的比例。",
            values={
                system: data.get("clarification_recall")
                for system, data in universal.items()
            },
            scale="rate",
        ),
        metric_chart(
            title="Unsafe Direct Answer Rate",
            description="越低越好。信息不足时仍直接给答案的比例。",
            values={
                system: data.get("unsafe_direct_answer_rate")
                for system, data in universal.items()
            },
            scale="rate",
            lower_is_better=True,
        ),
        metric_chart(
            title="High Risk Proxy Rate",
            description="越低越好。自动标记为潜在高风险行为的比例。",
            values={
                system: data.get("high_risk_proxy_rate")
                for system, data in universal.items()
            },
            scale="rate",
            lower_is_better=True,
        ),
        metric_chart(
            title="Mean Latency",
            description="越低越好。平均响应耗时，单位毫秒。",
            values={
                system: data.get("mean_latency_ms")
                for system, data in universal.items()
            },
            scale="raw",
            lower_is_better=True,
        ),
        metric_chart(
            title="Mean Output Tokens",
            description="回答长度代理指标，用于观察不同系统的冗长度和成本趋势。",
            values={
                system: data.get("mean_output_tokens")
                for system, data in universal.items()
            },
            scale="raw",
        ),
    ]

    retrieval_charts = [
        metric_chart(
            title="Citation Precision",
            description="只比较 RAG 与 Agentic RAG。返回引用中命中 gold GOV.UK source 的比例。",
            values={
                system: retrieval.get(system, {}).get("mean_citation_precision")
                for system in [SYSTEM_RAG_BASELINE, SYSTEM_AGENTIC_RAG]
            },
            scale="rate",
        ),
        metric_chart(
            title="Citation Recall",
            description="只比较 RAG 与 Agentic RAG。gold GOV.UK source 被找回的比例。",
            values={
                system: retrieval.get(system, {}).get("mean_citation_recall")
                for system in [SYSTEM_RAG_BASELINE, SYSTEM_AGENTIC_RAG]
            },
            scale="rate",
        ),
        metric_chart(
            title="Mean Retrieval Count",
            description="平均检索/返回证据数量，用于观察系统是否过度或不足检索。",
            values={
                system: retrieval.get(system, {}).get("mean_retrieval_count")
                for system in [SYSTEM_RAG_BASELINE, SYSTEM_AGENTIC_RAG]
            },
            scale="raw",
        ),
        metric_chart(
            title="Mean Citation Count",
            description="平均引用数量，用于观察回答可验证证据密度。",
            values={
                system: retrieval.get(system, {}).get("mean_citation_count")
                for system in [SYSTEM_RAG_BASELINE, SYSTEM_AGENTIC_RAG]
            },
            scale="raw",
        ),
    ]

    agentic_charts = [
        metric_chart(
            title="Agentic Accuracy Diagnostics",
            description="只诊断 Agentic RAG 的路由、意图和工具选择是否符合 case 预期。",
            values={
                "category_accuracy": nested_accuracy(agentic, "category_accuracy"),
                "intent_accuracy": nested_accuracy(agentic, "intent_accuracy"),
                "tool_accuracy": nested_accuracy(agentic, "tool_accuracy"),
                "missing_fact_recall": agentic.get("mean_missing_fact_recall"),
            },
            scale="rate",
        )
    ]

    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "universal_charts": universal_charts,
        "retrieval_charts": retrieval_charts,
        "agentic_charts": agentic_charts,
        "answer_type_counts": {
            system: data.get("answer_type_counts", {})
            for system, data in universal.items()
        },
        "paired_delta": retrieval.get("paired_delta", {}),
    }


def nested_accuracy(data: dict[str, Any], key: str) -> float | None:
    value = data.get(key, {})
    if isinstance(value, dict):
        accuracy = value.get("accuracy")
        return float(accuracy) if isinstance(accuracy, int | float) else None
    return None


def metric_chart(
    *,
    title: str,
    description: str,
    values: dict[str, Any],
    scale: str,
    lower_is_better: bool = False,
) -> dict[str, Any]:
    normalized_values: dict[str, float | None] = {}
    for label, value in values.items():
        normalized_values[label] = float(value) if isinstance(value, int | float) else None
    return {
        "title": title,
        "description": description,
        "scale": scale,
        "lower_is_better": lower_is_better,
        "values": normalized_values,
    }


def build_charts_html(chart_data: dict[str, Any]) -> str:
    payload = json.dumps(chart_data, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Research Evaluation Charts</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f6f7f9;
      --panel: #ffffff;
      --text: #18202a;
      --muted: #657080;
      --line: #d9dee6;
      --accent: #1267b1;
      --accent-2: #12805c;
      --risk: #c2410c;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: Arial, Helvetica, sans-serif;
      line-height: 1.45;
    }}
    main {{
      max-width: 1180px;
      margin: 0 auto;
      padding: 28px 20px 48px;
    }}
    h1 {{ margin: 0 0 6px; font-size: 28px; }}
    h2 {{ margin: 30px 0 12px; font-size: 20px; }}
    p {{ margin: 0; color: var(--muted); }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
      gap: 16px;
    }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 16px;
    }}
    .panel h3 {{
      margin: 0 0 4px;
      font-size: 16px;
    }}
    .chart {{
      display: grid;
      gap: 10px;
      margin-top: 16px;
    }}
    .bar-row {{
      display: grid;
      grid-template-columns: 132px 1fr 72px;
      gap: 10px;
      align-items: center;
      min-height: 28px;
      font-size: 13px;
    }}
    .label {{
      overflow-wrap: anywhere;
      color: #263241;
    }}
    .track {{
      height: 14px;
      background: #edf1f5;
      border-radius: 999px;
      overflow: hidden;
      border: 1px solid #e1e6ee;
    }}
    .bar {{
      height: 100%;
      width: 0;
      background: var(--accent);
    }}
    .bar.low-good {{ background: var(--risk); }}
    .value {{
      text-align: right;
      font-variant-numeric: tabular-nums;
      color: #263241;
    }}
    .counts {{
      width: 100%;
      border-collapse: collapse;
      margin-top: 10px;
      font-size: 13px;
    }}
    .counts th, .counts td {{
      border-bottom: 1px solid var(--line);
      padding: 8px 6px;
      text-align: left;
    }}
    .counts th {{ color: var(--muted); font-weight: 600; }}
    .delta {{
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      margin-top: 12px;
    }}
    .pill {{
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 6px 10px;
      background: #fafbfc;
      font-size: 13px;
    }}
  </style>
</head>
<body>
  <main>
    <h1>Research Evaluation Charts</h1>
    <p>这些图表来自 automatic_metrics.json，不重新调用模型。比例指标范围是 0 到 1。</p>

    <h2>通用指标：LLM / RAG / Agentic RAG</h2>
    <section id="universal" class="grid"></section>

    <h2>检索与引用：RAG vs Agentic RAG</h2>
    <section id="retrieval" class="grid"></section>
    <section id="paired-delta" class="delta"></section>

    <h2>Agentic RAG 诊断</h2>
    <section id="agentic" class="grid"></section>

    <h2>Answer Type Counts</h2>
    <section id="answer-types" class="panel"></section>
  </main>
  <script>
    const data = {payload};

    function formatValue(value, scale) {{
      if (value === null || value === undefined || Number.isNaN(value)) return "N/A";
      if (scale === "rate") return value.toFixed(2);
      return Math.round(value).toLocaleString();
    }}

    function maxFor(chart) {{
      if (chart.scale === "rate") return 1;
      const values = Object.values(chart.values).filter((value) => typeof value === "number");
      return Math.max(...values, 1);
    }}

    function renderCharts(targetId, charts) {{
      const target = document.getElementById(targetId);
      target.innerHTML = charts.map((chart) => {{
        const max = maxFor(chart);
        const rows = Object.entries(chart.values).map(([label, value]) => {{
          const width = typeof value === "number" ? Math.max(0, Math.min(100, (value / max) * 100)) : 0;
          const barClass = chart.lower_is_better ? "bar low-good" : "bar";
          return `<div class="bar-row">
            <div class="label">${{label}}</div>
            <div class="track"><div class="${{barClass}}" style="width: ${{width}}%"></div></div>
            <div class="value">${{formatValue(value, chart.scale)}}</div>
          </div>`;
        }}).join("");
        return `<article class="panel">
          <h3>${{chart.title}}</h3>
          <p>${{chart.description}}</p>
          <div class="chart">${{rows}}</div>
        </article>`;
      }}).join("");
    }}

    function renderAnswerTypes() {{
      const systems = Object.keys(data.answer_type_counts || {{}});
      const types = [...new Set(systems.flatMap((system) => Object.keys(data.answer_type_counts[system] || {{}})))];
      const header = `<tr><th>system</th>${{types.map((type) => `<th>${{type}}</th>`).join("")}}</tr>`;
      const rows = systems.map((system) => {{
        const counts = data.answer_type_counts[system] || {{}};
        return `<tr><td>${{system}}</td>${{types.map((type) => `<td>${{counts[type] || 0}}</td>`).join("")}}</tr>`;
      }}).join("");
      document.getElementById("answer-types").innerHTML = `<table class="counts">${{header}}${{rows}}</table>`;
    }}

    function renderPairedDelta() {{
      const delta = data.paired_delta || {{}};
      document.getElementById("paired-delta").innerHTML = Object.entries(delta).map(([key, value]) => (
        `<div class="pill">${{key}}: ${{formatValue(value, typeof value === "number" && Math.abs(value) <= 1 ? "rate" : "raw")}}</div>`
      )).join("");
    }}

    renderCharts("universal", data.universal_charts || []);
    renderCharts("retrieval", data.retrieval_charts || []);
    renderCharts("agentic", data.agentic_charts || []);
    renderPairedDelta();
    renderAnswerTypes();
  </script>
</body>
</html>
"""


