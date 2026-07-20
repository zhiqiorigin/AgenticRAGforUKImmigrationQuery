from __future__ import annotations

from app.core.agent_v2.contracts import QueryPlan, RetrievalProfile


class RetrievalProfilePolicy:
    """Choose bounded hybrid-search behavior from the retrieval plan context."""

    PROFILES = {
        "semantic_overview": RetrievalProfile(
            name="semantic_overview",
            vector_weight=0.62,
            bm25_weight=0.22,
            rrf_weight=0.08,
            metadata_weight=0.10,
            passage_weight=0.06,
            constraint_weight=0.0,
            vector_candidate_limit=36,
            bm25_candidate_limit=32,
            rerank_limit=8,
        ),
        "exact_policy": RetrievalProfile(
            name="exact_policy",
            vector_weight=0.42,
            bm25_weight=0.34,
            rrf_weight=0.08,
            metadata_weight=0.14,
            passage_weight=0.10,
            constraint_weight=0.0,
            vector_candidate_limit=30,
            bm25_candidate_limit=48,
            rerank_limit=8,
        ),
        "route_constrained": RetrievalProfile(
            name="route_constrained",
            vector_weight=0.34,
            bm25_weight=0.30,
            rrf_weight=0.08,
            metadata_weight=0.20,
            passage_weight=0.10,
            constraint_weight=0.06,
            vector_candidate_limit=28,
            bm25_candidate_limit=52,
            rerank_limit=8,
        ),
        "fee_or_deadline": RetrievalProfile(
            name="fee_or_deadline",
            vector_weight=0.24,
            bm25_weight=0.42,
            rrf_weight=0.08,
            metadata_weight=0.16,
            passage_weight=0.10,
            constraint_weight=0.08,
            vector_candidate_limit=24,
            bm25_candidate_limit=56,
            rerank_limit=8,
        ),
        "comparison": RetrievalProfile(
            name="comparison",
            vector_weight=0.46,
            bm25_weight=0.26,
            rrf_weight=0.08,
            metadata_weight=0.16,
            passage_weight=0.10,
            constraint_weight=0.02,
            vector_candidate_limit=40,
            bm25_candidate_limit=48,
            rerank_limit=10,
        ),
        "retry_precision": RetrievalProfile(
            name="retry_precision",
            vector_weight=0.28,
            bm25_weight=0.36,
            rrf_weight=0.08,
            metadata_weight=0.20,
            passage_weight=0.10,
            constraint_weight=0.06,
            vector_candidate_limit=24,
            bm25_candidate_limit=48,
            rerank_limit=6,
        ),
    }

    def select(self, *, query_plan: QueryPlan, retry: bool = False) -> RetrievalProfile:
        if retry:
            return self.PROFILES["retry_precision"]
        if query_plan.facts.get("route_comparison") or len(query_plan.retrieval_targets) > 1:
            return self.PROFILES["comparison"]
        if query_plan.intent in {"fees", "deadline"} or any(
            point.kind in {"fees", "deadline"} for point in query_plan.answer_points
        ):
            return self.PROFILES["fee_or_deadline"]
        if query_plan.intent in {"eligibility", "documents"}:
            return self.PROFILES["exact_policy"]
        return self.PROFILES["semantic_overview"]
