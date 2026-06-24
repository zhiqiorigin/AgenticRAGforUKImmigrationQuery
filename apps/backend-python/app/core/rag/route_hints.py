"""High-confidence retrieval hints for standard RAG route queries."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.retrieval.route_registry import DEFAULT_ROUTE_REGISTRY


@dataclass(frozen=True)
class RAGRouteHint:
    category: str | None = None
    namespace: str | None = None


class RAGRouteHintResolver:
    """Adds light route awareness to standard RAG without using the agent router."""

    def resolve(self, question: str) -> RAGRouteHint:
        definition = DEFAULT_ROUTE_REGISTRY.resolve(question)
        if definition is None:
            return RAGRouteHint()
        return RAGRouteHint(category=definition.category, namespace=definition.route_id)
