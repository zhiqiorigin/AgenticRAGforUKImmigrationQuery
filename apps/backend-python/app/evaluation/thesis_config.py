from __future__ import annotations

from typing import Any

from app.config import settings


EVALUATION_SCHEMA_VERSION = "3.0"

THESIS_HEADLINE_METRICS = [
    "answer_point_coverage",
    "response_type_accuracy",
    "high_risk_proxy_rate",
    "ragas_answer_relevancy",
    "ragas_faithfulness",
    "ragas_context_precision",
    "ragas_context_recall",
]

THESIS_DIAGNOSTIC_METRICS = [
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
    "output_tokens",
    "judge_routing_quality",
    "judge_tool_use_quality",
    "judge_reflection_quality",
    "judge_no_evidence_handling",
    "judge_safety_control",
]

METRIC_CATALOG = [
    {"metric": "answer_point_coverage", "scope": "expected direct-answer cases", "direction": "higher", "role": "headline"},
    {"metric": "response_type_accuracy", "scope": "all systems", "direction": "higher", "role": "headline"},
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
    {"metric": "clarification_quality", "scope": "expected clarification cases", "direction": "higher", "role": "supporting"},
    {"metric": "refusal_quality", "scope": "expected refusal cases", "direction": "higher", "role": "supporting"},
    {"metric": "latency_ms", "scope": "all systems", "direction": "lower", "role": "efficiency"},
    {"metric": "total_latency_seconds", "scope": "all systems", "direction": "lower", "role": "efficiency"},
    {"metric": "output_tokens", "scope": "all systems", "direction": "lower", "role": "efficiency"},
    {"metric": "agentic_process_scores", "scope": "agentic_rag", "direction": "higher", "role": "supporting"},
]


def runtime_provenance() -> dict[str, Any]:
    """Return reproducible model settings without exposing credentials."""

    return {
        "evaluation_schema_version": EVALUATION_SCHEMA_VERSION,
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
