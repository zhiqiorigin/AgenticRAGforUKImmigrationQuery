from __future__ import annotations

from dataclasses import dataclass

from app.domain.immigration.categories import VECTOR_NAMESPACES


# The current GOV.UK index stores category and topic_slug at the top-level
# taxonomy boundary. Route page slugs such as ``global-talent`` are logical
# route hints, not physical namespaces, and must never be used as DB filters.
KNOWN_RETRIEVAL_NAMESPACES = frozenset(VECTOR_NAMESPACES.values())


@dataclass(frozen=True)
class RetrievalNamespaceRegistry:
    known_namespaces: frozenset[str] = KNOWN_RETRIEVAL_NAMESPACES

    def normalize(self, namespace: str | None) -> str | None:
        if not namespace:
            return None
        normalized = namespace.strip().lower()
        return normalized if normalized in self.known_namespaces else None

    def primary(self, *, route_namespace: str | None, category_namespace: str | None) -> str | None:
        """Prefer a valid route namespace, then a valid category namespace."""

        return self.normalize(route_namespace) or self.normalize(category_namespace)

    def alternates(self, namespaces: list[str | None], *, primary: str | None) -> list[str]:
        normalized: list[str] = []
        for namespace in namespaces:
            value = self.normalize(namespace)
            if value and value != primary and value not in normalized:
                normalized.append(value)
        return normalized
