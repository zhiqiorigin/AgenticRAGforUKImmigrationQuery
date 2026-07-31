from __future__ import annotations

from app.core.retrieval.pipeline import RetrievalEvidenceSelector
from app.core.retrieval.service import RetrievalResult


class EvidenceSelector:
    def __init__(self, selector: RetrievalEvidenceSelector | None = None):
        self._selector = selector or RetrievalEvidenceSelector()

    def select(
        self,
        *,
        query: str,
        results: list[RetrievalResult],
        limit: int,
        route_id: str | None,
    ) -> list[RetrievalResult]:
        return self._selector.select(
            question=query,
            results=results,
            limit=limit,
            route_id=route_id,
        )
