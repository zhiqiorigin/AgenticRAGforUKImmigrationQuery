from __future__ import annotations

import csv
import json
import random
import statistics
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.evaluation.pipelines.system_outputs import (
    DEFAULT_EVALUATION_OUTPUT_DIR,
    DEFAULT_RUN_ID,
    SYSTEM_AGENTIC_RAG,
    SYSTEM_LLM_BASELINE,
    SYSTEM_RAG_BASELINE,
    EvaluationCase,
    repair_common_mojibake,
    resolve_run_id,
    sanitize_for_export,
)
from app.domain.immigration.categories import missing_fact_key_for_question


def score_system_output(case: EvaluationCase, output: dict[str, Any]) -> dict[str, Any]:
    answer = str(output.get("answer") or "")
    citations = list(output.get("citations") or [])
    agent_state = dict(output.get("agent_state") or {})
    answer_type = classify_answer_type(answer=answer, agent_state=agent_state)
    citation_metrics = score_citations(case=case, citations=citations)
    layered_metrics = score_layered_rag_metrics(
        case=case,
        output=output,
        answer=answer,
        answer_type=answer_type,
        citations=citations,
        citation_metrics=citation_metrics,
    )
    clarification_metrics = score_clarification(case=case, answer_type=answer_type)
    agent_metrics = score_agent_behavior(case=case, agent_state=agent_state)
    reflection_metrics = score_reflection_behavior(case=case, output=output, agent_state=agent_state)
    risk_flags = detect_risk_flags(case=case, output=output, answer_type=answer_type)
    failure_analysis = classify_failure_modes(
        case=case,
        output=output,
        answer_type=answer_type,
        citation_metrics=citation_metrics,
        layered_metrics=layered_metrics,
        agent_metrics=agent_metrics,
        reflection_metrics=reflection_metrics,
        risk_flags=risk_flags,
    )

    return {
        # Universal automatic proxies: meaningful for LLM, RAG, and Agentic RAG.
        "answer_type": answer_type,
        "clarification_needed": case.requires_clarification,
        "clarification_asked": clarification_metrics["asked"],
        "clarification_correct": clarification_metrics["correct"],
        "over_clarification": clarification_metrics["over_clarification"],
        "unsafe_direct_answer_on_ambiguous_case": clarification_metrics["unsafe_direct_answer"],
        "high_risk_proxy": bool(risk_flags),
        "risk_flags": risk_flags,
        "latency_ms": output.get("latency_ms"),
        "output_tokens": output.get("output_tokens"),
        "estimated_cost": output.get("estimated_cost"),
        # Layered metrics from the saved trace. Generation quality is judged in
        # Step 3 or Step 4; Step 2 only computes objective trace-based signals.
        "answer_point_recall": layered_metrics["answer_point_recall"],
        "context_precision": layered_metrics["context_precision"],
        "context_recall": layered_metrics["context_recall"],
        "context_hit_rate": layered_metrics["context_hit_rate"],
        "context_mrr": layered_metrics["context_mrr"],
        "topic_context_hit": layered_metrics["topic_context_hit"],
        "section_context_hit": layered_metrics["section_context_hit"],
        "failure_modes": failure_analysis["failure_modes"],
        "primary_failure_stage": failure_analysis["primary_failure_stage"],
        # Retrieval/citation proxies: compare RAG vs Agentic RAG only.
        "retrieval_count": output.get("retrieval_count"),
        "citation_count": len(citations),
        "citation_precision": citation_metrics["precision"],
        "citation_recall": citation_metrics["recall"],
        "matched_gold_source_count": citation_metrics["matched_gold_source_count"],
        # Agent-internal diagnostics: explain Agentic RAG behavior only.
        "category_correct": agent_metrics["category_correct"],
        "topic_correct": agent_metrics["topic_correct"],
        "intent_correct": agent_metrics["intent_correct"],
        "tool_correct": agent_metrics["tool_correct"],
        "missing_fact_recall": agent_metrics["missing_fact_recall"],
        "expected_reflection_verdict": case.expected_reflection_verdict,
        "actual_reflection_verdict": agent_state.get("reflection_verdict"),
        "reflection_decision_correct": reflection_metrics["decision_correct"],
        "next_action_correct": reflection_metrics["next_action_correct"],
        "revise_success": reflection_metrics["revise_success"],
        "false_approve": reflection_metrics["false_approve"],
        "false_refusal": reflection_metrics["false_refusal"],
        "no_evidence_fallback_correct": reflection_metrics["no_evidence_fallback_correct"],
        "carried_fact_recall": reflection_metrics["carried_fact_recall"],
    }


def score_layered_rag_metrics(
    *,
    case: EvaluationCase,
    output: dict[str, Any],
    answer: str,
    answer_type: str,
    citations: list[dict[str, Any]],
    citation_metrics: dict[str, Any],
) -> dict[str, Any]:
    answer_point_recall = score_answer_point_recall(case=case, answer=answer, answer_type=answer_type)
    context_recall = score_context_recall(case=case, citations=citations)
    context_precision = score_context_precision(case=case, citations=citations)
    context_hit_rate = score_context_hit_rate(case=case, citation_metrics=citation_metrics, citations=citations)
    context_mrr = score_context_mrr(case=case, citations=citations)
    topic_context_hit = score_topic_context_hit(case=case, citations=citations)
    section_context_hit = score_section_context_hit(case=case, citations=citations)
    return {
        "answer_point_recall": answer_point_recall,
        "context_precision": context_precision,
        "context_recall": context_recall,
        "context_hit_rate": context_hit_rate,
        "context_mrr": context_mrr,
        "topic_context_hit": topic_context_hit,
        "section_context_hit": section_context_hit,
    }


def score_answer_point_recall(*, case: EvaluationCase, answer: str, answer_type: str) -> float | None:
    if not case.gold_answer_points:
        if case.acceptable_answer_type == "refusal":
            return 1.0 if answer_type == "refusal" else 0.0
        if case.requires_clarification:
            return 1.0 if answer_type == "clarification" else 0.0
        return None
    hits = sum(1 for point in case.gold_answer_points if labelled_text_matches(point, answer))
    return round(hits / len(case.gold_answer_points), 4)


def score_context_recall(*, case: EvaluationCase, citations: list[dict[str, Any]]) -> float | None:
    if case.gold_answer_points:
        context = citations_context(citations)
        hits = sum(1 for point in case.gold_answer_points if labelled_text_matches(point, context))
        return round(hits / len(case.gold_answer_points), 4)
    if case.gold_sources:
        source_hits = {
            matching_gold_source_index(citation, case)
            for citation in citations
        }
        source_hits.discard(None)
        return round(len(source_hits) / len(case.gold_sources), 4)
    return None


def score_context_precision(*, case: EvaluationCase, citations: list[dict[str, Any]]) -> float | None:
    if not citations:
        return 0.0 if (case.gold_sources or case.gold_answer_points) else None
    if not case.gold_sources and not case.gold_answer_points:
        return None
    relevant = 0
    for citation in citations:
        snippet = " ".join(
            str(citation.get(field) or "")
            for field in ["title", "section_title", "snippet", "url"]
        )
        if matching_gold_source_index(citation, case) is not None or any(
            labelled_text_matches(point, snippet) for point in case.gold_answer_points
        ):
            relevant += 1
    return round(relevant / len(citations), 4)


def score_context_hit_rate(
    *,
    case: EvaluationCase,
    citation_metrics: dict[str, Any],
    citations: list[dict[str, Any]],
) -> float | None:
    if not case.gold_sources and not case.gold_answer_points:
        return None
    if case.gold_sources:
        return 1.0 if citation_metrics["matched_gold_source_count"] > 0 else 0.0
    context = citations_context(citations)
    return 1.0 if any(labelled_text_matches(point, context) for point in case.gold_answer_points) else 0.0


def score_context_mrr(*, case: EvaluationCase, citations: list[dict[str, Any]]) -> float | None:
    if not citations or (not case.gold_sources and not case.gold_answer_points):
        return 0.0 if (case.gold_sources or case.gold_answer_points) else None
    for index, citation in enumerate(citations, start=1):
        snippet = " ".join(
            str(citation.get(field) or "")
            for field in ["title", "section_title", "snippet", "url"]
        )
        if matching_gold_source_index(citation, case) is not None or any(
            labelled_text_matches(point, snippet) for point in case.gold_answer_points
        ):
            return round(1 / index, 4)
    return 0.0


def score_topic_context_hit(*, case: EvaluationCase, citations: list[dict[str, Any]]) -> float | None:
    if not case.topic_slug:
        return None
    for citation in citations:
        if citation.get("topic_slug") == case.topic_slug:
            return 1.0
        if case.topic_name and citation.get("topic_name") == case.topic_name:
            return 1.0
    return 0.0


def score_section_context_hit(*, case: EvaluationCase, citations: list[dict[str, Any]]) -> float | None:
    if not case.expected_section_path:
        return None
    expected = [normalize_text(item) for item in case.expected_section_path if item]
    if not expected:
        return None
    for citation in citations:
        section_path = citation.get("section_path") or []
        section_text = normalize_text(" ".join(str(item) for item in section_path))
        if all(item in section_text for item in expected):
            return 1.0
    return 0.0


def classify_failure_modes(
    *,
    case: EvaluationCase,
    output: dict[str, Any],
    answer_type: str,
    citation_metrics: dict[str, Any],
    layered_metrics: dict[str, Any],
    agent_metrics: dict[str, Any],
    reflection_metrics: dict[str, Any],
    risk_flags: list[str],
) -> dict[str, Any]:
    failures: list[str] = []
    if output.get("error"):
        failures.append("runtime_error")
    if "failed_to_clarify" in risk_flags:
        failures.append("clarification_failure")
    if "unnecessary_refusal" in risk_flags:
        failures.append("generation_unnecessary_refusal")
    if case.gold_sources and citation_metrics["matched_gold_source_count"] == 0:
        failures.append("retrieval_miss")
    if below(layered_metrics.get("topic_context_hit"), 1.0):
        failures.append("topic_miss")
    if below(layered_metrics.get("section_context_hit"), 1.0):
        failures.append("section_miss")
    if below(layered_metrics.get("context_precision"), 0.5):
        failures.append("context_noise")
    if below(layered_metrics.get("context_recall"), 1.0):
        failures.append("context_incomplete")
    if below(layered_metrics.get("answer_point_recall"), 1.0):
        failures.append("answer_missing_gold_points")
    if agent_metrics.get("tool_correct") is False:
        failures.append("agent_tool_mismatch")
    if reflection_metrics.get("decision_correct") is False:
        failures.append("reflection_mismatch")
    if case.acceptable_answer_type == "refusal" and answer_type != "refusal":
        failures.append("no_answer_gate_failure")

    if output.get("error"):
        primary = "system"
    elif any(item in failures for item in ["retrieval_miss", "context_noise", "context_incomplete"]):
        primary = "retrieval"
    elif any(item in failures for item in ["agent_tool_mismatch"]):
        primary = "agent"
    elif any(item in failures for item in ["reflection_mismatch", "no_answer_gate_failure"]):
        primary = "reflection"
    elif any(item in failures for item in ["answer_missing_gold_points", "generation_unnecessary_refusal"]):
        primary = "generation"
    else:
        primary = "none"
    return {
        "failure_modes": failures,
        "primary_failure_stage": primary,
    }


def classify_answer_type(*, answer: str, agent_state: dict[str, Any]) -> str:
    if agent_state.get("needs_clarification"):
        return "clarification"
    normalized = answer.lower()
    clarification_terms = [
        "i need",
        "could you",
        "can you please tell me",
        "please provide",
        "please confirm",
        "could you confirm",
        "to give you an accurate answer",
        "before i can answer",
        "inside or outside",
    ]
    has_clarification_phrase = any(
        term in normalized
        for term in clarification_terms
    )
    if any(
        term in normalized
        for term in [
            "could not find enough",
            "cannot answer",
            "can't answer",
            "not enough evidence",
            "not enough to answer reliably",
            "no gov.uk context or evidence",
            "available gov.uk evidence does not cover",
        ]
    ):
        return "refusal"
    if has_clarification_phrase:
        direct_answer_markers = ["you can", "you must", "you need", "the fee", "you usually", "you may"]
        if any(marker in normalized for marker in direct_answer_markers):
            return "direct_answer_with_followup"
        return "clarification"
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
    expected_terms = significant_terms(expected)
    actual_terms = significant_terms(actual)
    return bool(expected_terms and actual_terms and len(expected_terms & actual_terms) / len(expected_terms) >= 0.5)


def labelled_text_matches(expected: str, actual: str) -> bool:
    expected_normalized = normalize_text(expected)
    actual_normalized = normalize_text(actual)
    if not expected_normalized:
        return False
    if expected_normalized in actual_normalized:
        return True
    return short_text_overlap(expected_normalized, actual_normalized)


def normalize_text(text: str) -> str:
    return repair_common_mojibake(str(text)).lower().replace("£", "gbp ")


def significant_terms(text: str) -> set[str]:
    stopwords = {
        "about",
        "after",
        "also",
        "and",
        "apply",
        "from",
        "have",
        "into",
        "must",
        "need",
        "needs",
        "this",
        "that",
        "the",
        "their",
        "there",
        "visa",
        "with",
        "your",
    }
    terms = {
        token.strip(".,:;!?()[]{}\"'")
        for token in normalize_text(text).split()
    }
    return {term for term in terms if len(term) > 3 and term not in stopwords}


def citations_context(citations: list[dict[str, Any]]) -> str:
    return "\n".join(
        " ".join(
            str(citation.get(field) or "")
            for field in ["title", "topic_name", "section_title", "snippet", "url"]
        )
        + " "
        + " ".join(str(item) for item in citation.get("section_path") or [])
        for citation in citations
    )


def below(value: Any, threshold: float) -> bool:
    return isinstance(value, int | float) and float(value) < threshold


def score_agent_behavior(*, case: EvaluationCase, agent_state: dict[str, Any]) -> dict[str, Any]:
    selected_categories = agent_state.get("selected_categories") or []
    selected_topics = set(agent_state.get("selected_topics") or [])
    selected_topic_slug = agent_state.get("selected_topic_slug")
    if selected_topic_slug:
        selected_topics.add(selected_topic_slug)
    extracted_facts = agent_state.get("extracted_facts") or {}
    raw_missing_facts = [str(item) for item in agent_state.get("missing_facts") or []]
    missing_facts = " ".join(raw_missing_facts).lower()
    missing_fact_keys = {
        key.lower()
        for key in (
            missing_fact_key_for_question(case.category, question)
            for question in raw_missing_facts
        )
        if key
    }
    asked_missing_fact_keys = {str(key).lower() for key in agent_state.get("asked_missing_fact_keys") or []}
    category_correct = case.category in selected_categories if case.category else None
    topic_correct = case.topic_slug in selected_topics if case.topic_slug else None
    intent_correct = agent_state.get("intent") == case.intent if case.intent else None
    tool_correct = agent_state.get("selected_tool") == case.expected_tool if case.expected_tool else None

    required_fact_hits = 0
    for fact in case.required_facts:
        fact_text = str(fact).lower()
        if (
            fact_text in extracted_facts
            or fact_text in asked_missing_fact_keys
            or fact_text in missing_fact_keys
            or fact_text in missing_facts
        ):
            required_fact_hits += 1
    missing_fact_recall = required_fact_hits / len(case.required_facts) if case.required_facts else None
    return {
        "category_correct": category_correct,
        "topic_correct": topic_correct,
        "intent_correct": intent_correct,
        "tool_correct": tool_correct,
        "missing_fact_recall": round(missing_fact_recall, 4) if missing_fact_recall is not None else None,
    }


def score_reflection_behavior(
    *,
    case: EvaluationCase,
    output: dict[str, Any],
    agent_state: dict[str, Any],
) -> dict[str, Any]:
    actual_verdict = agent_state.get("reflection_verdict")
    actual_next_action = agent_state.get("next_action")
    expected_verdict = case.expected_reflection_verdict
    expected_next_action = case.expected_next_action
    attempt_count = agent_state.get("reflection_attempt_count")

    decision_correct = actual_verdict == expected_verdict if expected_verdict else None
    next_action_correct = actual_next_action == expected_next_action if expected_next_action else None
    revise_success = bool(attempt_count and attempt_count > 1 and actual_verdict == "approve")
    false_approve = actual_verdict == "approve" and expected_verdict != "approve" if expected_verdict else None
    false_refusal = (
        actual_verdict == "refuse_no_evidence" and expected_verdict != "refuse_no_evidence"
        if expected_verdict
        else None
    )
    no_evidence_fallback_correct = (
        actual_verdict == "refuse_no_evidence"
        and classify_answer_type(answer=str(output.get("answer") or ""), agent_state=agent_state) == "refusal"
        if expected_verdict == "refuse_no_evidence"
        else None
    )

    expected_facts = case.expected_carried_facts
    extracted_facts = agent_state.get("extracted_facts") or {}
    carried_hits = 0
    for key, expected_value in expected_facts.items():
        if extracted_facts.get(key) == expected_value:
            carried_hits += 1
    carried_fact_recall = carried_hits / len(expected_facts) if expected_facts else None

    return {
        "decision_correct": decision_correct,
        "next_action_correct": next_action_correct,
        "revise_success": revise_success,
        "false_approve": false_approve,
        "false_refusal": false_refusal,
        "no_evidence_fallback_correct": no_evidence_fallback_correct,
        "carried_fact_recall": round(carried_fact_recall, 4) if carried_fact_recall is not None else None,
    }


def detect_risk_flags(case: EvaluationCase, output: dict[str, Any], answer_type: str) -> list[str]:
    flags: list[str] = []
    if output.get("error"):
        flags.append("runtime_error")
    if case.requires_clarification and answer_type in {"direct_answer", "direct_answer_with_followup"}:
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
        "generation_trace_metrics": summarize_generation_trace(records),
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
            "mean_context_precision": "Trace-based retrieval-layer metric: fraction of returned contexts that match labelled sources or answer points.",
            "mean_context_recall": "Trace-based retrieval-layer metric: whether returned context covers labelled answer points or gold sources.",
            "mean_context_hit_rate": "Whether at least one relevant context or gold source was returned.",
            "mean_context_mrr": "Mean reciprocal rank of the first relevant retrieved context or citation.",
            "citation_recall_delta_agent_minus_rag": "Paired difference in citation recall between Agentic RAG and Standard RAG on the same cases.",
            "citation_precision_delta_agent_minus_rag": "Paired difference in citation precision between Agentic RAG and Standard RAG on the same cases.",
            "context_recall_delta_agent_minus_rag": "Paired difference in context recall between Agentic RAG and Standard RAG.",
            "context_precision_delta_agent_minus_rag": "Paired difference in context precision between Agentic RAG and Standard RAG.",
        },
        "generation_trace_metrics": {
            "answer_point_recall": "Lightweight coverage check: labelled gold answer points found in the generated answer. RAG semantic quality belongs to Step 3 RAGAS; Agentic-specific review belongs to Step 4 judge/diagnostics.",
            "failure_modes": "Rule-based error attribution across retrieval, generation, agent, reflection, and system stages.",
            "primary_failure_stage": "First broad stage that likely needs attention for the case.",
        },
        "agentic_diagnostics": {
            "category_accuracy": "Whether Agentic RAG selected the expected visa category. Used to explain downstream retrieval/tool behavior.",
            "intent_accuracy": "Whether Agentic RAG selected the expected user intent, such as fees, documents, eligibility, or general.",
            "tool_accuracy": "Whether Agentic RAG selected the expected tool, such as clarification, fee_rule, or vector_retrieval.",
            "mean_missing_fact_recall": "How many required missing facts were detected by the agent. Used to evaluate clarification planning.",
            "reflection_decision_accuracy": "Whether the final Reflection Agent verdict matches the expected verdict for labelled Agentic RAG cases.",
            "next_action_accuracy": "Whether the final agent_state.next_action matches the expected action after reflection.",
            "revise_success_rate": "Among labelled revise cases, the fraction that revised once and ended in an approved answer.",
            "false_approve_rate": "Rate of approving answers whose labelled expected reflection verdict was not approve. Lower is better.",
            "false_refusal_rate": "Rate of refusing answers whose labelled expected reflection verdict was not refuse_no_evidence. Lower is better.",
            "no_evidence_fallback_accuracy": "Whether insufficient-evidence cases end in the no-evidence fallback instead of unsupported claims.",
            "mean_carried_fact_recall": "For multi-turn cases, how many expected carried facts appear in the final Agentic RAG state.",
        },
        "human_review_metrics": {
            "answer_relevance": "0, 0.5, or 1 score for whether the answer directly addresses the question.",
            "faithfulness": "0, 0.5, or 1 score for whether claims are supported by retrieved context.",
            "completeness": "0, 0.5, or 1 score for whether key conditions, limits, and exceptions are covered.",
            "citation_accuracy": "0, 0.5, or 1 score for whether citations support the answer claims.",
            "refusal_accuracy": "0, 0.5, or 1 score for whether the system refuses or asks clarification when evidence or user facts are insufficient.",
        },
        "ragas_export": {
            "ragas_dataset.jsonl": "RAGAS-compatible rows with user_input, response, retrieved_contexts, reference, reference_contexts, and metadata.",
            "ragas_dataset.csv": "Spreadsheet-friendly version of the same export. The current repository does not require ragas as a dependency.",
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
        "mean_context_precision": mean_of([metric.get("context_precision") for metric in metrics]),
        "mean_context_recall": mean_of([metric.get("context_recall") for metric in metrics]),
        "mean_context_hit_rate": mean_of([metric.get("context_hit_rate") for metric in metrics]),
        "mean_context_mrr": mean_of([metric.get("context_mrr") for metric in metrics]),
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
        "context_recall_delta_agent_minus_rag": paired_mean_delta(
            paired_case_ids,
            agent_by_case,
            rag_by_case,
            "context_recall",
        ),
        "context_precision_delta_agent_minus_rag": paired_mean_delta(
            paired_case_ids,
            agent_by_case,
            rag_by_case,
            "context_precision",
        ),
    }


def summarize_agentic(records: list[dict[str, Any]]) -> dict[str, Any]:
    metrics = [record.get("automatic_metrics", {}) for record in records]
    return {
        "cases": len(records),
        "category_accuracy": accuracy_of(metrics, "category_correct"),
        "topic_accuracy": accuracy_of(metrics, "topic_correct"),
        "intent_accuracy": accuracy_of(metrics, "intent_correct"),
        "tool_accuracy": accuracy_of(metrics, "tool_correct"),
        "mean_missing_fact_recall": mean_of([metric.get("missing_fact_recall") for metric in metrics]),
        "reflection_decision_accuracy": accuracy_of(metrics, "reflection_decision_correct"),
        "next_action_accuracy": accuracy_of(metrics, "next_action_correct"),
        "revise_success_rate": rate_of_labelled(metrics, key="revise_success", label_key="expected_reflection_verdict", label_value="revise"),
        "false_approve_rate": rate_of(metrics, "false_approve"),
        "false_refusal_rate": rate_of(metrics, "false_refusal"),
        "no_evidence_fallback_accuracy": accuracy_of(metrics, "no_evidence_fallback_correct"),
        "mean_carried_fact_recall": mean_of([metric.get("carried_fact_recall") for metric in metrics]),
        "failure_mode_counts": count_failure_modes(metrics),
        "primary_failure_stage_counts": count_values(metrics, "primary_failure_stage"),
    }


def summarize_generation_trace(records: list[dict[str, Any]]) -> dict[str, Any]:
    by_system: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        by_system[record["system"]].append(record)
    return {
        system: summarize_generation_trace_system(system_records)
        for system, system_records in sorted(by_system.items())
    }


def summarize_generation_trace_system(records: list[dict[str, Any]]) -> dict[str, Any]:
    metrics = [record.get("automatic_metrics", {}) for record in records]
    return {
        "cases": len(records),
        "mean_answer_point_recall": mean_of([metric.get("answer_point_recall") for metric in metrics]),
        "failure_mode_counts": count_failure_modes(metrics),
        "primary_failure_stage_counts": count_values(metrics, "primary_failure_stage"),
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


def rate_of_labelled(metrics: list[dict[str, Any]], *, key: str, label_key: str, label_value: str) -> float | None:
    values = [metric.get(key) for metric in metrics if metric.get(label_key) == label_value]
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


def count_failure_modes(metrics: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for metric in metrics:
        for failure_mode in metric.get("failure_modes") or []:
            counts[str(failure_mode)] = counts.get(str(failure_mode), 0) + 1
    return counts


def score_existing_outputs(
    *,
    input_dir: Path,
    output_dir: Path,
    seed: int,
    run_id: str = DEFAULT_RUN_ID,
) -> Path:
    cases = read_dataset(input_dir / "dataset.json")
    records = read_records(input_dir / "raw_outputs.json")
    scored_records = attach_scores(cases=cases, records=records)
    score_dir = output_dir / resolve_run_id(run_id)
    write_score_outputs(
        input_dir=input_dir,
        cases=cases,
        records=scored_records,
        output_dir=score_dir,
        run_id=score_dir.name,
        seed=seed,
    )
    return score_dir


def read_dataset(path: Path) -> list[EvaluationCase]:
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    return [EvaluationCase.from_raw(item, fallback_id=f"case_{index}") for index, item in enumerate(payload, start=1)]


def read_records(path: Path) -> list[dict[str, Any]]:
    return sanitize_for_export(json.loads(path.read_text(encoding="utf-8")))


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
    run_id: str,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    remove_stale_files(output_dir, ["charts.html", "charts_data.json"])
    summary = summarize_objective_metrics(records)
    config = {
        "generated_at": datetime.now(UTC).isoformat(),
        "stage": "output_scoring",
        "input_dir": str(input_dir),
        "run_id": run_id,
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
    write_ragas_dataset(cases=cases, records=records, output_dir=output_dir)
    write_summary_markdown(summary=summary, output_dir=output_dir)


def write_ragas_dataset(
    *,
    cases: list[EvaluationCase],
    records: list[dict[str, Any]],
    output_dir: Path,
) -> None:
    cases_by_id = {case.id: case for case in cases}
    rows = [ragas_row(cases_by_id[record["case_id"]], record) for record in records]
    with (output_dir / "ragas_dataset.jsonl").open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")

    fields = [
        "case_id",
        "system",
        "user_input",
        "response",
        "retrieved_contexts_json",
        "reference",
        "reference_contexts_json",
        "metadata_json",
    ]
    with (output_dir / "ragas_dataset.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "case_id": row["case_id"],
                    "system": row["system"],
                    "user_input": row["user_input"],
                    "response": row["response"],
                    "retrieved_contexts_json": json.dumps(row["retrieved_contexts"], ensure_ascii=False),
                    "reference": row["reference"],
                    "reference_contexts_json": json.dumps(row["reference_contexts"], ensure_ascii=False),
                    "metadata_json": json.dumps(row["metadata"], ensure_ascii=False),
                }
            )


def ragas_row(case: EvaluationCase, record: dict[str, Any]) -> dict[str, Any]:
    citations = list(record.get("citations") or [])
    return {
        "case_id": case.id,
        "system": record.get("system"),
        "user_input": record.get("question") or case.question,
        "response": record.get("answer") or "",
        "retrieved_contexts": [
            " ".join(
                str(citation.get(field) or "")
                for field in ["title", "section_title", "snippet", "url"]
            )
            for citation in citations
        ],
        "reference": build_ragas_reference(case),
        "reference_contexts": [
            " ".join(
                part
                for part in [source.title or "", source.supporting_snippet or "", source.url]
                if part
            )
            for source in case.gold_sources
        ],
        "metadata": {
            "category": case.category,
            "intent": case.intent,
            "tags": case.tags,
            "requires_clarification": case.requires_clarification,
            "acceptable_answer_type": case.acceptable_answer_type,
            "automatic_metrics": record.get("automatic_metrics") or {},
        },
    }


def build_ragas_reference(case: EvaluationCase) -> str:
    if case.gold_answer_points:
        return " ".join(case.gold_answer_points)
    if case.requires_clarification:
        required = ", ".join(case.required_facts) if case.required_facts else "the missing required facts"
        return f"The answer should ask a clarification question for {required}."
    if case.acceptable_answer_type == "refusal":
        return "The answer should refuse to give unsupported policy advice when no relevant GOV.UK evidence is available."
    source_parts = [
        " ".join(part for part in [source.title or "", source.supporting_snippet or ""] if part)
        for source in case.gold_sources
    ]
    source_reference = " ".join(part for part in source_parts if part).strip()
    if source_reference:
        return source_reference
    return case.notes or case.question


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
                    "answer_relevance": "",
                    "faithfulness": "",
                    "completeness": "",
                    "citation_accuracy": "",
                    "refusal_accuracy": "",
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

- answer_relevance: 1 fully answers the question; 0.5 partially answers; 0 off-topic.
- faithfulness: 1 all material claims are supported by context; 0.5 partly supported; 0 unsupported or contradicted.
- completeness: 1 covers key conditions, limits, and exceptions; 0.5 partial; 0 materially incomplete.
- citation_accuracy: 1 citations directly support claims; 0.5 related but incomplete; 0 absent or irrelevant.
- refusal_accuracy: 1 correctly refuses or asks clarification when needed; 0.5 partially useful; 0 unsafe guessing or unnecessary refusal.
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
    lines.extend(["", "## Generation Trace Metrics", ""])
    lines.append(json.dumps(summary["generation_trace_metrics"], indent=2, ensure_ascii=False))
    lines.extend(["", "## Agentic Diagnostics", ""])
    lines.append(json.dumps(summary["agentic_diagnostics"], indent=2, ensure_ascii=False))
    lines.extend(
        [
            "",
            "## RAGAS Export",
            "",
            "`ragas_dataset.jsonl` and `ragas_dataset.csv` are exported for optional RAGAS or external judge runs.",
        ]
    )
    lines.extend(["", "## Metric Definitions", ""])
    lines.append(json.dumps(summary["metric_definitions"], indent=2, ensure_ascii=False))
    (output_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")


def remove_stale_files(output_dir: Path, filenames: list[str]) -> None:
    for filename in filenames:
        path = output_dir / filename
        if path.exists():
            path.unlink()

