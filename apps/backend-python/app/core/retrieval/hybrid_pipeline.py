from __future__ import annotations

import asyncio
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.config import settings
from app.core.model_providers.registry import ModelProviderRegistry, get_model_provider_registry
from app.core.retrieval.methods.contracts import RetrievalMethodInput
from app.core.retrieval.methods.dense import DenseRetriever, SqlDenseRetriever
from app.core.retrieval.methods.fusion import ReciprocalRankFusion
from app.core.retrieval.methods.neural_rerank import NeuralReranker
from app.core.retrieval.methods.selection import EvidenceSelector
from app.core.retrieval.methods.sparse import SparseRetriever, SqlSparseRetriever
from app.core.retrieval.service import RetrievalResult


@dataclass(frozen=True)
class HybridSearchResult:
    results: list[RetrievalResult]
    trace: dict


class HybridRetrievalPipeline:
    """Parallel retrieval -> RRF -> neural Top-N rerank -> evidence selection."""

    def __init__(
        self,
        *,
        dense: DenseRetriever | None = None,
        sparse: SparseRetriever | None = None,
        fusion: ReciprocalRankFusion | None = None,
        reranker: NeuralReranker | None = None,
        selector: EvidenceSelector | None = None,
        providers: ModelProviderRegistry | None = None,
    ):
        providers = providers or get_model_provider_registry()
        self._dense = dense or SqlDenseRetriever(providers.embedding)
        self._sparse = sparse or SqlSparseRetriever()
        self._fusion = fusion or ReciprocalRankFusion()
        self._reranker = reranker or NeuralReranker(providers.rerank)
        self._selector = selector or EvidenceSelector()

    async def search(
        self,
        *,
        db: Session,
        query: str,
        top_k: int,
        knowledge_base_id: str | None = None,
        category: str | None = None,
        namespace: str | None = None,
        route_id: str | None = None,
    ) -> HybridSearchResult:
        dense_request = RetrievalMethodInput(
            db=db,
            query=query,
            limit=settings.retrieval_vector_candidate_limit,
            knowledge_base_id=knowledge_base_id,
            category=category,
            namespace=namespace,
            route_id=route_id,
        )
        sparse_request = RetrievalMethodInput(
            db=db,
            query=query,
            limit=settings.retrieval_bm25_candidate_limit,
            knowledge_base_id=knowledge_base_id,
            category=category,
            namespace=namespace,
            route_id=route_id,
        )
        dense_output, sparse_output = await asyncio.gather(
            self._dense.retrieve(dense_request),
            self._sparse.retrieve(sparse_request),
        )
        fused, rrf_scores = self._fusion.fuse(
            [dense_output.results, sparse_output.results],
            limit=max(
                settings.retrieval_fusion_candidate_limit,
                settings.retrieval_rerank_limit,
            ),
        )
        rerank_window = fused[: settings.retrieval_rerank_limit]
        reranked, rerank_trace = await self._reranker.rerank(
            query=query,
            results=rerank_window,
        )
        evidence_limit = min(top_k, settings.retrieval_evidence_limit)
        selected = self._selector.select(
            query=query,
            results=reranked,
            limit=evidence_limit,
            route_id=route_id,
        )
        return HybridSearchResult(
            results=selected,
            trace={
                "schema_version": "hybrid-retrieval.v1",
                "configured_limits": {
                    "dense": settings.retrieval_vector_candidate_limit,
                    "sparse": settings.retrieval_bm25_candidate_limit,
                    "fusion": settings.retrieval_fusion_candidate_limit,
                    "neural_rerank": settings.retrieval_rerank_limit,
                    "evidence": evidence_limit,
                },
                "stages": {
                    "parallel": {
                        "dense": dense_output.trace,
                        "sparse": sparse_output.trace,
                    },
                    "fusion": {
                        "method": "rrf",
                        "constant": self._fusion.constant,
                        "candidate_count": len(fused),
                        "scores": rrf_scores,
                    },
                    "neural_rerank": rerank_trace,
                    "selection": {
                        "candidate_count": len(reranked),
                        "selected_count": len(selected),
                    },
                },
                "selected_candidate_ids": [item.chunk_id for item in selected],
            },
        )
