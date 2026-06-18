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
    ranked_category_candidates,
    topic_name_for_slug,
    vector_namespace_for_category,
)


@dataclass(frozen=True)
class AgentRoute:
    category: str | None
    topic_slug: str | None
    topic_name: str | None
    selected_namespace: str | None
    intent: str
    extracted_facts: dict[str, Any]
    missing_facts: list[str]
    selected_tool: str
    alternate_categories: list[str]

    @property
    def needs_clarification(self) -> bool:
        return bool(self.missing_facts)

    @property
    def selected_categories(self) -> list[str]:
        return [self.category] if self.category else []

    @property
    def selected_topics(self) -> list[str]:
        return [self.topic_slug] if self.topic_slug else []

    @property
    def alternate_namespaces(self) -> list[str]:
        namespaces = []
        for category in self.alternate_categories:
            namespace = vector_namespace_for_category(category)
            if namespace and namespace not in namespaces:
                namespaces.append(namespace)
        return namespaces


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
        ranked_categories = ranked_category_candidates(question, limit=3)
        alternate_categories = [
            item
            for item in ranked_categories
            if item != selected_category
        ][:2]
        selected_topic_slug = selected_category
        selected_topic_name = topic_name_for_slug(selected_topic_slug)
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
            topic_slug=selected_topic_slug,
            topic_name=selected_topic_name,
            selected_namespace=selected_namespace,
            intent=intent,
            extracted_facts=extracted_facts,
            missing_facts=missing_facts,
            selected_tool=selected_tool,
            alternate_categories=alternate_categories,
        )
