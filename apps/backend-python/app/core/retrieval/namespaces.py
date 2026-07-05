from __future__ import annotations

from dataclasses import dataclass

from app.domain.immigration.categories import RETRIEVAL_TOPIC_NAMESPACES


# The current GOV.UK index stores physical retrieval namespaces at the GOV.UK
# Visas and immigration topic boundary. Route page slugs such as
# ``global-talent`` are logical route ids, not DB namespaces.
KNOWN_RETRIEVAL_NAMESPACES = frozenset(RETRIEVAL_TOPIC_NAMESPACES.values())


@dataclass(frozen=True)
class RetrievalNamespaceRegistry:
    known_namespaces: frozenset[str] = KNOWN_RETRIEVAL_NAMESPACES

    def normalize(self, namespace: str | None) -> str | None:
        if not namespace:
            return None
        normalized = namespace.strip().lower()
        return normalized if normalized in self.known_namespaces else None

    def primary(self, *, route_namespace: str | None, category_namespace: str | None) -> str | None:
        """Return the physical retrieval namespace.

        Parameter names are kept for compatibility. Semantically,
        ``category_namespace`` is the GOV.UK topic namespace. Route slugs should
        normally fail normalization here and remain logical ``route_id`` values.
        """

        return self.normalize(route_namespace) or self.normalize(category_namespace)

    def alternates(self, namespaces: list[str | None], *, primary: str | None) -> list[str]:
        normalized: list[str] = []
        for namespace in namespaces:
            value = self.normalize(namespace)
            if value and value != primary and value not in normalized:
                normalized.append(value)
        return normalized
