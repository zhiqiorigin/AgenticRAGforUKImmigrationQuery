"""High-confidence retrieval hints for standard RAG route queries."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.retrieval.route_registry import DEFAULT_ROUTE_REGISTRY


@dataclass(frozen=True)
class RAGRouteHint:
    # Backward-compatible storage fields. ``category`` is the GOV.UK topic slug;
    # ``namespace`` is the canonical route id, not a physical DB namespace.
    category: str | None = None
    namespace: str | None = None

    @property
    def topic_slug(self) -> str | None:
        return self.category

    @property
    def route_id(self) -> str | None:
        return self.namespace


class RAGRouteHintResolver:
    """Adds light route awareness to standard RAG without using the agent router."""

    def resolve(self, question: str) -> RAGRouteHint:
        definition = DEFAULT_ROUTE_REGISTRY.resolve(question)
        if definition is None:
            return RAGRouteHint()
        return RAGRouteHint(category=definition.topic_slug, namespace=definition.route_id)
