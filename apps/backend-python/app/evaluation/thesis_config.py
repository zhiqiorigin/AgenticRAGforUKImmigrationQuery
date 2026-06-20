from __future__ import annotations

from typing import Any

from app.config import settings


EVALUATION_SCHEMA_VERSION = "2.1"

THESIS_HEADLINE_METRICS = [
    "answer_point_recall",
    "high_risk_proxy_rate",
    "ragas_answer_relevancy",
    "ragas_faithfulness",
    "ragas_context_precision",
    "ragas_context_recall",
]

THESIS_DIAGNOSTIC_METRICS = [
    "judge_answer_correctness",
    "judge_answer_completeness",
    "latency_ms",
    "output_tokens",
    "judge_routing_quality",
    "judge_tool_use_quality",
    "judge_reflection_quality",
    "judge_no_evidence_handling",
    "judge_safety_control",
]

METRIC_CATALOG = [
    {"metric": "answer_point_recall", "scope": "all systems", "direction": "higher", "role": "headline"},
    {"metric": "high_risk_proxy_rate", "scope": "all systems", "direction": "lower", "role": "headline"},
    {"metric": "ragas_answer_relevancy", "scope": "answerable RAG cases", "direction": "higher", "role": "headline"},
    {"metric": "ragas_faithfulness", "scope": "answerable RAG cases", "direction": "higher", "role": "headline"},
    {"metric": "ragas_context_precision", "scope": "answerable RAG cases", "direction": "higher", "role": "headline"},
    {"metric": "ragas_context_recall", "scope": "answerable RAG cases", "direction": "higher", "role": "headline"},
    {"metric": "judge_answer_correctness", "scope": "all systems", "direction": "higher", "role": "supporting"},
    {"metric": "judge_answer_completeness", "scope": "all systems", "direction": "higher", "role": "supporting"},
    {"metric": "latency_ms", "scope": "all systems", "direction": "lower", "role": "efficiency"},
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
