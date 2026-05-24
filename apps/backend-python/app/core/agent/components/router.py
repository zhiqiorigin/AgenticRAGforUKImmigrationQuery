from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.core.agent.components.fact_extractor import extract_user_facts
from app.core.agent.tools.tool_selector import ToolSelector
from app.domain.immigration.categories import (
    detect_category,
    detect_intent,
    missing_required_facts,
    missing_required_facts_from_facts,
    vector_namespace_for_category,
)


@dataclass(frozen=True)
class AgentRoute:
    category: str | None
    selected_namespace: str | None
    intent: str
    extracted_facts: dict[str, Any]
    missing_facts: list[str]
    selected_tool: str

    @property
    def needs_clarification(self) -> bool:
        return bool(self.missing_facts)

    @property
    def selected_categories(self) -> list[str]:
        return [self.category] if self.category else []


class AgentRouter:
    def __init__(self, tool_selector: ToolSelector | None = None):
        self.tool_selector = tool_selector or ToolSelector()

    def route(
        self,
        question: str,
        category: str | None = None,
        known_facts: dict[str, Any] | None = None,
        prior_intent: str | None = None,
    ) -> AgentRoute:
        # Routing is deterministic: classify the question, merge any remembered
        # facts, identify what is still missing, then choose the first tool.
        selected_category = category or detect_category(question)
        selected_namespace = vector_namespace_for_category(selected_category)
        intent = prior_intent or detect_intent(question)
        extracted_facts = {
            **(known_facts or {}),
            **extract_user_facts(question, selected_category),
        }
        if selected_category and (known_facts or prior_intent):
            # In multi-turn flows, use the merged fact bag rather than only
            # scanning the latest question. This lets a prior clarification
            # answer satisfy a required fact.
            missing_facts = missing_required_facts_from_facts(
                category=selected_category,
                intent=intent,
                facts=extracted_facts,
            )
        else:
            missing_facts = missing_required_facts(question, selected_category) if selected_category else []
        selected_tool = self.tool_selector.select(
            intent=intent,
            missing_facts=missing_facts,
            category=selected_category,
        )

        return AgentRoute(
            category=selected_category,
            selected_namespace=selected_namespace,
            intent=intent,
            extracted_facts=extracted_facts,
            missing_facts=missing_facts,
            selected_tool=selected_tool,
        )
