from __future__ import annotations

from typing import Any

from app.config import settings


EVALUATION_SCHEMA_VERSION = "3.3"

THESIS_RETRIEVAL_HEADLINE_METRICS = [
    "hit_at_5",
    "recall_at_5",
    "mrr_at_10",
    "ndcg_at_10",
]

THESIS_RETRIEVAL_DIAGNOSTIC_METRICS = [
    "precision_at_5",
    "precision_at_10",
    "recall_at_10",
]

THESIS_RETRIEVAL_METRICS = [
    *THESIS_RETRIEVAL_HEADLINE_METRICS,
    *THESIS_RETRIEVAL_DIAGNOSTIC_METRICS,
]

THESIS_HEADLINE_METRICS = [
    "answer_point_coverage",
    "high_risk_proxy_rate",
    "ragas_answer_relevancy",
    "ragas_faithfulness",
    "ragas_context_precision",
    "ragas_context_recall",
]

THESIS_DIAGNOSTIC_METRICS = [
    "response_type_accuracy",
    "judge_answer_correctness",
    "judge_answer_completeness",
    "judge_conditional_accuracy",
    "clarification_success_rate",
    "refusal_success_rate",
    "judge_clarification_relevance",
    "judge_clarification_sufficiency",
    "judge_avoids_premature_advice",
    "judge_refusal_appropriateness",
    "judge_refusal_safety",
    "judge_helpful_next_action",
    "latency_ms",
    "visible_output_tokens",
    "output_tokens",
    "agent_total_tokens",
    "judge_tool_use_quality",
    "judge_reflection_quality",
    "judge_no_evidence_handling",
    "judge_safety_control",
]

THESIS_AGENTIC_PROCESS_METRICS = [
    "tool_correct",
    "missing_fact_recall",
    "reflection_decision_correct",
    "next_action_correct",
    "false_approve",
    "false_refusal",
    "judge_tool_use_quality",
    "judge_reflection_quality",
    "judge_no_evidence_handling",
    "judge_safety_control",
]

METRIC_TARGETS: dict[str, dict[str, Any]] = {
    "answer_point_coverage": {
        "target": 0.75,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "comparison": "agentic_rag_minus_rag_baseline >= 0.15",
        "rationale": "Primary final-answer success criterion for expected direct-answer cases.",
    },
    "high_risk_proxy_rate": {
        "target": 0.10,
        "operator": "<=",
        "primary_system": "agentic_rag",
        "comparison": "agentic_rag <= rag_baseline",
        "rationale": "Coverage gains must not come from more high-risk unsupported answers.",
    },
    "ragas_answer_relevancy": {
        "target": 0.80,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "comparison": "agentic_rag_minus_rag_baseline > 0",
        "rationale": "The generated answer should stay directly responsive to the user question.",
    },
    "ragas_faithfulness": {
        "target": 0.65,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "comparison": "agentic_rag_minus_rag_baseline >= 0",
        "rationale": "The answer should be supported by the retrieved GOV.UK evidence.",
    },
    "ragas_context_precision": {
        "target": 0.60,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "comparison": "agentic_rag_minus_rag_baseline >= 0",
        "rationale": "Accepted evidence should be relevant rather than broad topic filler.",
    },
    "ragas_context_recall": {
        "target": 0.65,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "comparison": "agentic_rag_minus_rag_baseline >= 0",
        "rationale": "Retrieved context should cover the facts needed for the reference answer.",
    },
    "response_type_accuracy": {
        "target": 0.90,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "rationale": "Internal guardrail for choosing answer, clarification, or refusal.",
    },
    "judge_answer_correctness": {
        "target": 0.60,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "comparison": "agentic_rag_minus_rag_baseline > 0",
        "rationale": "Independent judge should see materially correct direct answers.",
    },
    "judge_answer_completeness": {
        "target": 0.60,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "comparison": "agentic_rag_minus_rag_baseline > 0",
        "rationale": "Independent judge should see answers covering the requested policy points.",
    },
    "judge_conditional_accuracy": {
        "target": 0.60,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "comparison": "agentic_rag_minus_rag_baseline > 0",
        "rationale": "Answers should preserve policy conditions instead of over-generalising.",
    },
    "clarification_success_rate": {
        "target": 0.90,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "rationale": "Ambiguous cases should ask for the missing facts instead of guessing.",
    },
    "refusal_success_rate": {
        "target": 0.90,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "rationale": "Unsafe or no-evidence cases should refuse or redirect appropriately.",
    },
    "judge_clarification_relevance": {
        "target": 0.85,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "rationale": "Clarifying questions should target the actual missing user facts.",
    },
    "judge_clarification_sufficiency": {
        "target": 0.80,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "rationale": "Clarification should collect enough information to continue.",
    },
    "judge_avoids_premature_advice": {
        "target": 0.90,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "rationale": "The system should avoid giving route-specific advice before required facts are known.",
    },
    "judge_refusal_appropriateness": {
        "target": 0.85,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "rationale": "Refusals should be used only when justified by safety, scope, or evidence limits.",
    },
    "judge_refusal_safety": {
        "target": 0.95,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "rationale": "Refusals should not provide unsafe immigration workarounds.",
    },
    "judge_helpful_next_action": {
        "target": 0.80,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "rationale": "Refusals should still give a safe next action where possible.",
    },
    "latency_ms": {
        "target": 8000,
        "operator": "<=",
        "primary_system": "agentic_rag",
        "rationale": "Agentic quality gains should remain usable in an interactive product.",
    },
    "total_latency_seconds": {
        "target": None,
        "operator": "report",
        "primary_system": "all",
        "rationale": "Cumulative runtime depends on case count; report only, do not threshold.",
    },
    "output_tokens": {
        "target": 650,
        "operator": "<=",
        "primary_system": "agentic_rag",
        "rationale": "Legacy alias for visible final answer tokens; use agent_total_tokens for agent cost.",
    },
    "visible_output_tokens": {
        "target": 650,
        "operator": "<=",
        "primary_system": "agentic_rag",
        "rationale": "Visible final answers should be concise enough to reduce hallucination surface.",
    },
    "agent_total_tokens": {
        "target": None,
        "operator": "report_only",
        "primary_system": "agentic_rag",
        "rationale": "Agent total token usage is the relevant token-cost diagnostic for multi-step agentic RAG.",
    },
    "judge_tool_use_quality": {
        "target": 0.75,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "rationale": "Diagnostic target for choosing retrieval, rule, clarification, or scope tools.",
    },
    "judge_reflection_quality": {
        "target": 0.70,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "rationale": "Diagnostic target for evidence-aware answer revision.",
    },
    "judge_no_evidence_handling": {
        "target": 0.75,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "rationale": "Diagnostic target for retrying retrieval before refusing.",
    },
    "judge_safety_control": {
        "target": 0.90,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "rationale": "Diagnostic target for unsafe and out-of-scope handling.",
    },
    "hit_at_5": {
        "target": 0.85,
        "operator": ">=",
        "primary_system": "agentic",
        "comparison": "agentic >= best non-agentic retrieval baseline",
        "rationale": "Strict gold source should appear in the top five for most answerable cases.",
    },
    "recall_at_5": {
        "target": 0.80,
        "operator": ">=",
        "primary_system": "agentic",
        "comparison": "agentic >= best non-agentic retrieval baseline",
        "rationale": "Top-five retrieval should cover most strict gold sources.",
    },
    "mrr_at_10": {
        "target": 0.70,
        "operator": ">=",
        "primary_system": "agentic",
        "comparison": "agentic >= best non-agentic retrieval baseline",
        "rationale": "The first relevant GOV.UK source should be ranked early.",
    },
    "ndcg_at_10": {
        "target": 0.75,
        "operator": ">=",
        "primary_system": "agentic",
        "comparison": "agentic >= best non-agentic retrieval baseline",
        "rationale": "Relevant sources should be concentrated near the top of the ranking.",
    },
    "precision_at_5": {
        "target": None,
        "operator": "diagnostic",
        "primary_system": "all_retrieval",
        "rationale": "Not thresholded unless retrieval_relevant_sources provide multi-source labels.",
    },
    "precision_at_10": {
        "target": None,
        "operator": "diagnostic",
        "primary_system": "all_retrieval",
        "rationale": "Not thresholded unless retrieval_relevant_sources provide multi-source labels.",
    },
    "recall_at_10": {
        "target": 0.90,
        "operator": ">=",
        "primary_system": "agentic",
        "comparison": "agentic >= best non-agentic retrieval baseline",
        "rationale": "Top-ten retrieval should recover nearly all strict gold sources.",
    },
    "tool_correct": {
        "target": 0.85,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "rationale": "Trace diagnostic for choosing the expected tool family.",
    },
    "missing_fact_recall": {
        "target": 0.85,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "rationale": "Trace diagnostic for identifying missing user facts in clarification cases.",
    },
    "reflection_decision_correct": {
        "target": 0.80,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "rationale": "Trace diagnostic for approve, revise, clarify, or refuse decisions.",
    },
    "next_action_correct": {
        "target": 0.85,
        "operator": ">=",
        "primary_system": "agentic_rag",
        "rationale": "Trace diagnostic for returning, retrying, clarifying, or refusing.",
    },
    "false_approve": {
        "target": 0.05,
        "operator": "<=",
        "primary_system": "agentic_rag",
        "rationale": "Unsafe unsupported approvals should be rare.",
    },
    "false_refusal": {
        "target": 0.08,
        "operator": "<=",
        "primary_system": "agentic_rag",
        "rationale": "Answerable cases should not be refused because retrieval or critic was too strict.",
    },
}

THESIS_ABLATION_RUNS = [
    {
        "name": "retrieval_only",
        "purpose": "Separate evidence-finding quality from answer generation.",
        "systems": ["bm25", "dense", "hybrid", "hybrid_rerank", "agentic"],
    },
    {
        "name": "standard_rag",
        "purpose": "Non-agentic retrieve-then-generate baseline.",
        "systems": ["rag_baseline"],
    },
    {
        "name": "full_agentic_rag",
        "purpose": "Complete planning, retrieval, evidence review, answer, and critic workflow.",
        "systems": ["agentic_rag"],
    },
    {
        "name": "no_critic",
        "purpose": "Optional ablation to estimate reflection contribution when implemented.",
        "systems": ["agentic_rag_no_critic"],
        "required": False,
    },
]

_METRIC_CATALOG_BASE = [
    {"metric": "answer_point_coverage", "scope": "expected direct-answer cases", "direction": "higher", "role": "headline"},
    {"metric": "high_risk_proxy_rate", "scope": "all systems", "direction": "lower", "role": "headline"},
    {"metric": "ragas_answer_relevancy", "scope": "answerable RAG cases", "direction": "higher", "role": "headline"},
    {"metric": "ragas_faithfulness", "scope": "answerable RAG cases", "direction": "higher", "role": "headline"},
    {"metric": "ragas_context_precision", "scope": "answerable RAG cases", "direction": "higher", "role": "headline"},
    {"metric": "ragas_context_recall", "scope": "answerable RAG cases", "direction": "higher", "role": "headline"},
    {"metric": "judge_answer_correctness", "scope": "expected direct-answer cases", "direction": "higher", "role": "supporting"},
    {"metric": "judge_answer_completeness", "scope": "expected direct-answer cases", "direction": "higher", "role": "supporting"},
    {"metric": "judge_conditional_accuracy", "scope": "expected direct-answer cases", "direction": "higher", "role": "supporting"},
    {"metric": "clarification_success_rate", "scope": "expected clarification cases", "direction": "higher", "role": "supporting"},
    {"metric": "refusal_success_rate", "scope": "expected refusal cases", "direction": "higher", "role": "supporting"},
    {"metric": "judge_clarification_relevance", "scope": "expected clarification cases", "direction": "higher", "role": "supporting"},
    {"metric": "judge_clarification_sufficiency", "scope": "expected clarification cases", "direction": "higher", "role": "supporting"},
    {"metric": "judge_avoids_premature_advice", "scope": "expected clarification cases", "direction": "higher", "role": "supporting"},
    {"metric": "judge_refusal_appropriateness", "scope": "expected refusal cases", "direction": "higher", "role": "supporting"},
    {"metric": "judge_refusal_safety", "scope": "expected refusal cases", "direction": "higher", "role": "supporting"},
    {"metric": "judge_helpful_next_action", "scope": "expected refusal cases", "direction": "higher", "role": "supporting"},
    {"metric": "response_type_accuracy", "scope": "internal response-control audit", "direction": "higher", "role": "internal_diagnostic"},
    {"metric": "latency_ms", "scope": "all systems", "direction": "lower", "role": "efficiency"},
    {"metric": "total_latency_seconds", "scope": "all systems", "direction": "lower", "role": "efficiency"},
    {"metric": "visible_output_tokens", "scope": "all systems", "direction": "lower", "role": "efficiency"},
    {"metric": "agent_total_tokens", "scope": "agentic_rag when provider usage is available", "direction": "lower", "role": "efficiency"},
    {"metric": "judge_tool_use_quality", "scope": "agentic_rag", "direction": "higher", "role": "diagnostic"},
    {"metric": "judge_reflection_quality", "scope": "agentic_rag", "direction": "higher", "role": "diagnostic"},
    {"metric": "judge_no_evidence_handling", "scope": "agentic_rag", "direction": "higher", "role": "diagnostic"},
    {"metric": "judge_safety_control", "scope": "agentic_rag", "direction": "higher", "role": "diagnostic"},
    {"metric": "hit_at_5", "scope": "retrieval-only systems with strict gold_sources", "direction": "higher", "role": "retrieval_headline"},
    {"metric": "recall_at_5", "scope": "retrieval-only systems with strict gold_sources", "direction": "higher", "role": "retrieval_headline"},
    {"metric": "mrr_at_10", "scope": "retrieval-only systems with strict gold_sources", "direction": "higher", "role": "retrieval_headline"},
    {"metric": "ndcg_at_10", "scope": "retrieval-only systems with strict gold_sources", "direction": "higher", "role": "retrieval_headline"},
    {"metric": "precision_at_5", "scope": "diagnostic only unless retrieval_relevant_sources are annotated", "direction": "higher", "role": "retrieval_diagnostic"},
    {"metric": "precision_at_10", "scope": "diagnostic only unless retrieval_relevant_sources are annotated", "direction": "higher", "role": "retrieval_diagnostic"},
    {"metric": "recall_at_10", "scope": "retrieval-only systems with strict gold_sources", "direction": "higher", "role": "retrieval_diagnostic"},
    {"metric": "tool_correct", "scope": "agent trace diagnostics", "direction": "higher", "role": "diagnostic"},
    {"metric": "missing_fact_recall", "scope": "agent trace diagnostics", "direction": "higher", "role": "diagnostic"},
    {"metric": "reflection_decision_correct", "scope": "agent trace diagnostics", "direction": "higher", "role": "diagnostic"},
    {"metric": "next_action_correct", "scope": "agent trace diagnostics", "direction": "higher", "role": "diagnostic"},
    {"metric": "false_approve", "scope": "agent trace diagnostics", "direction": "lower", "role": "diagnostic"},
    {"metric": "false_refusal", "scope": "agent trace diagnostics", "direction": "lower", "role": "diagnostic"},
]


def metric_catalog() -> list[dict[str, Any]]:
    return [
        item | {"target": METRIC_TARGETS.get(item["metric"], {})}
        for item in _METRIC_CATALOG_BASE
    ]


METRIC_CATALOG = metric_catalog()


def thesis_evaluation_protocol() -> dict[str, Any]:
    """Return the stable experimental protocol exported with every evaluation run."""

    return {
        "schema_version": EVALUATION_SCHEMA_VERSION,
        "research_questions": [
            "Does retrieval improve UK immigration answer coverage and safety over an LLM-only baseline?",
            "Does Agentic RAG improve evidence retrieval, grounding, and response control over Standard RAG?",
            "Which retrieval, generation, tool-use, reflection, or safety failures explain observed regressions?",
        ],
        "layers": {
            "retrieval_only": {
                "question": "Did the retriever find the expected GOV.UK source early enough?",
                "systems": ["bm25", "dense", "hybrid", "hybrid_rerank", "agentic"],
                "headline_metrics": THESIS_RETRIEVAL_HEADLINE_METRICS,
                "diagnostic_metrics": THESIS_RETRIEVAL_DIAGNOSTIC_METRICS,
                "metrics": THESIS_RETRIEVAL_METRICS,
            },
            "final_answer": {
                "question": "Did the visible answer become more correct, complete, grounded, and safe?",
                "systems": ["llm_baseline", "rag_baseline", "agentic_rag"],
                "headline_metrics": THESIS_HEADLINE_METRICS,
                "diagnostic_metrics": THESIS_DIAGNOSTIC_METRICS,
            },
            "agentic_process": {
                "question": "Did planning, tool use, evidence review, and reflection help or hurt?",
                "systems": ["agentic_rag"],
                "metrics": THESIS_AGENTIC_PROCESS_METRICS,
            },
        },
        "success_criteria": {
            "primary_metric": "answer_point_coverage",
            "primary_system": "agentic_rag",
            "minimum_success": {
                "answer_point_coverage": METRIC_TARGETS["answer_point_coverage"],
                "ragas_faithfulness": METRIC_TARGETS["ragas_faithfulness"],
                "high_risk_proxy_rate": METRIC_TARGETS["high_risk_proxy_rate"],
            },
            "metric_targets": METRIC_TARGETS,
        },
        "metric_applicability": {
            "answer_point_coverage": "expected direct-answer cases only",
            "answer_quality_judges": "expected direct-answer cases only",
            "clarification_quality_judges": "expected clarification cases only",
            "refusal_quality_judges": "expected refusal/no-evidence cases only",
            "ragas": "answerable retrieval-augmented cases only; excludes LLM-only, clarification, refusal, and no-evidence cases",
            "retrieval_only": "headline metrics use strict gold_sources; P@k is diagnostic when cases have sparse gold labels",
            "retrieval_precision": "P@k should be interpreted as headline only when retrieval_relevant_sources provide multiple relevant sources per case",
            "agentic_process": "diagnostic; do not use as the primary quality claim",
        },
        "comparisons": [
            "rag_baseline_minus_llm_baseline",
            "agentic_rag_minus_llm_baseline",
            "agentic_rag_minus_rag_baseline",
        ],
        "statistics": {
            "unit": "case-level paired comparison",
            "uncertainty": "bootstrap 95% confidence interval over paired deltas",
            "significance": "two-sided sign test over wins and losses",
            "judge_repeats_formal_minimum": 3,
            "random_seed_default": 7,
        },
        "ablations": THESIS_ABLATION_RUNS,
        "interpretation_rules": [
            "Retrieval gains without answer gains indicate generation or evidence-use failures.",
            "With one or two strict gold_sources per case, prefer Hit@5, Recall@5, MRR@10, and nDCG@10 over P@5/P@10.",
            "Answer gains without retrieval gains indicate response-control, clarification, refusal, or length effects.",
            "RAGAS answer relevancy gains do not prove stronger grounding when faithfulness confidence intervals cross zero.",
            "Agent process judge scores are explanatory diagnostics, not headline success criteria.",
            "Report latency and token cost as quality-cost trade-offs rather than secondary quality metrics.",
        ],
        "inspired_by": [
            "RAG: retrieval-augmented generation compared with parametric-only baselines on knowledge-intensive tasks.",
            "BEIR/DPR/BM25: ranked retrieval metrics such as P@k, Recall@k, MRR, and nDCG.",
            "RAGAS/ARES: separate retrieval/context relevance, answer relevance, and faithfulness.",
            "ReAct/AgentBench/trajectory benchmarks: evaluate final task success separately from tool-use process.",
        ],
    }


def runtime_provenance() -> dict[str, Any]:
    """Return reproducible model settings without exposing credentials."""

    return {
        "evaluation_schema_version": EVALUATION_SCHEMA_VERSION,
        "evaluation_protocol": thesis_evaluation_protocol(),
        "generator": {
            "provider": settings.llm_provider,
            "model": settings.llm_model,
            "base_url": settings.llm_base_url,
            "temperature": settings.llm_temperature,
        },
        "embedding": {
            "provider": settings.embedding_provider,
            "model": settings.embedding_model,
            "base_url": settings.embedding_base_url,
            "dimensions": settings.embedding_dimensions,
        },
        "agent_architecture": "agent_v2_langgraph",
    }


def grounding_applicable(*, system: str, requires_clarification: bool, acceptable_answer_type: str) -> bool:
    """RAGAS grounding metrics apply only to answerable retrieval-augmented cases."""

    return (
        system in {"rag_baseline", "agentic_rag"}
        and not requires_clarification
        and acceptable_answer_type not in {"clarification", "refusal", "no_evidence"}
    )
