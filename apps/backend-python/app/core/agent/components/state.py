"""State assembly component for thesis-stage Agentic RAG."""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class AgentWorkingState:
    question: str
    category: str | None = None
    prior_intent: str | None = None
    known_facts: dict[str, Any] = field(default_factory=dict)
    asked_missing_facts: list[str] = field(default_factory=list)
    asked_missing_fact_keys: list[str] = field(default_factory=list)


class AgentStateBuilder:
    """Builds the working state used by planning and tool selection."""

    def build(
        self,
        *,
        question: str,
        category: str | None = None,
        prior_intent: str | None = None,
        known_facts: dict[str, Any] | None = None,
        asked_missing_facts: list[str] | None = None,
        asked_missing_fact_keys: list[str] | None = None,
    ) -> AgentWorkingState:
        return AgentWorkingState(
            question=question,
            category=category,
            prior_intent=prior_intent,
            known_facts=known_facts or {},
            asked_missing_facts=asked_missing_facts or [],
            asked_missing_fact_keys=asked_missing_fact_keys or [],
        )
