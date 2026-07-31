from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.core.retrieval.route_registry import DEFAULT_ROUTE_REGISTRY
from app.domain.immigration.categories import detect_category


@dataclass(frozen=True)
class MemoryContextualization:
    question: str
    applied: bool = False
    source_message_id: str | None = None


def contextualize_follow_up_question(
    question: str,
    conversation_memory: dict[str, Any] | None,
) -> MemoryContextualization:
    """Resolve a bounded follow-up from prior user data without reusing prior answers.

    Assistant final answers remain available in the structured memory channel for
    conversational continuity, but they are deliberately excluded from retrieval
    query construction so historical policy claims cannot become current evidence.
    """

    if not conversation_memory or _has_route_anchor(question):
        return MemoryContextualization(question=question)

    words = question.split()
    if len(words) > 18:
        return MemoryContextualization(question=question)

    recent_turns = conversation_memory.get("recent_turns") or []
    for turn in reversed(recent_turns):
        if turn.get("role") != "user":
            continue
        prior_question = str(turn.get("content") or "").strip()
        if not prior_question or not _has_route_anchor(prior_question):
            continue
        return MemoryContextualization(
            question=f"{prior_question}\nCurrent follow-up: {question}",
            applied=True,
            source_message_id=str(turn.get("message_id") or "") or None,
        )

    return MemoryContextualization(question=question)


def _has_route_anchor(question: str) -> bool:
    return (
        DEFAULT_ROUTE_REGISTRY.resolve(question) is not None
        or detect_category(question) is not None
    )
