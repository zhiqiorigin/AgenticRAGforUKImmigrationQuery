from __future__ import annotations

from dataclasses import replace

from app.core.retrieval.service import RetrievalResult


class ReciprocalRankFusion:
    def __init__(self, *, constant: int = 60):
        if constant < 1:
            raise ValueError("RRF constant must be positive")
        self.constant = constant

    def fuse(
        self,
        ranked_lists: list[list[RetrievalResult]],
        *,
        limit: int,
    ) -> tuple[list[RetrievalResult], dict[str, float]]:
        scores: dict[str, float] = {}
        strongest: dict[str, RetrievalResult] = {}
        first_seen: dict[str, tuple[int, int]] = {}
        for list_index, items in enumerate(ranked_lists):
            for rank, item in enumerate(items, start=1):
                scores[item.chunk_id] = scores.get(item.chunk_id, 0.0) + 1 / (
                    self.constant + rank
                )
                first_seen.setdefault(item.chunk_id, (list_index, rank))
                current = strongest.get(item.chunk_id)
                if current is None or item.score > current.score:
                    strongest[item.chunk_id] = item
        ordered_ids = sorted(
            scores,
            key=lambda item_id: (-scores[item_id], first_seen[item_id]),
        )[:limit]
        return (
            [
                replace(strongest[item_id], score=round(scores[item_id], 8))
                for item_id in ordered_ids
            ],
            {item_id: scores[item_id] for item_id in ordered_ids},
        )
