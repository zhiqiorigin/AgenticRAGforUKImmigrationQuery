from __future__ import annotations

from typing import Protocol

from sqlalchemy import text

from app.core.model_providers.protocols import EmbeddingModelProvider
from app.core.retrieval.methods.contracts import RetrievalMethodInput, RetrievalMethodOutput
from app.core.retrieval.methods.rows import apply_scope, candidate_query
from app.core.retrieval.service import RetrievalResult
from app.core.retrieval.query_expansion import build_retrieval_query
from app.models.document_chunk import DocumentChunk


class DenseRetriever(Protocol):
    async def retrieve(self, request: RetrievalMethodInput) -> RetrievalMethodOutput: ...


class SqlDenseRetriever:
    def __init__(self, embedding: EmbeddingModelProvider):
        self._embedding = embedding

    async def retrieve(self, request: RetrievalMethodInput) -> RetrievalMethodOutput:
        retrieval_query = build_retrieval_query(request.query)
        embedding = await self._embedding.embed_query(retrieval_query.original)
        distance = DocumentChunk.embedding.cosine_distance(embedding).label("distance")
        query = candidate_query(request.db, include_distance=distance)
        query = apply_scope(
            query,
            knowledge_base_id=request.knowledge_base_id,
            namespace=request.namespace or request.category,
        )
        rows = query.order_by(text("distance")).limit(request.limit).all()
        results = [
            RetrievalResult(
                chunk_id=str(row.id),
                document_id=str(row.document_id),
                title=row.title,
                url=row.url,
                category=row.category,
                topic_name=(row.metadata_json or {}).get("topic_name"),
                topic_slug=(row.metadata_json or {}).get("topic_slug"),
                category_path=(row.metadata_json or {}).get("category_path", []),
                section_path=(row.metadata_json or {}).get("section_path", []),
                section_title=row.section_title,
                content=row.content,
                score=round(1 - float(row.distance), 6),
                vector_rank=rank,
            )
            for rank, row in enumerate(rows, start=1)
        ]
        return RetrievalMethodOutput(
            method="dense",
            results=results,
            trace={
                "candidate_count": len(results),
                "embedding_provider": self._embedding.provider,
                "embedding_model": self._embedding.model_name,
            },
        )
