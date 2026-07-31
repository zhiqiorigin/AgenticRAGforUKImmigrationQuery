from __future__ import annotations

from typing import Protocol

from sqlalchemy import or_

from app.core.retrieval.bm25 import BM25Document, BM25Scorer, tokenize
from app.core.retrieval.methods.contracts import RetrievalMethodInput, RetrievalMethodOutput
from app.core.retrieval.methods.rows import apply_scope, candidate_query
from app.core.retrieval.query_expansion import build_retrieval_query
from app.core.retrieval.service import RetrievalResult
from app.models.document_chunk import DocumentChunk
from app.models.source_document import SourceDocument


class SparseRetriever(Protocol):
    async def retrieve(self, request: RetrievalMethodInput) -> RetrievalMethodOutput: ...


class SqlSparseRetriever:
    def __init__(self, scorer: BM25Scorer | None = None):
        self._scorer = scorer or BM25Scorer()

    async def retrieve(self, request: RetrievalMethodInput) -> RetrievalMethodOutput:
        retrieval_query = build_retrieval_query(request.query)
        terms = tokenize(retrieval_query.expanded)[:16]
        if not terms:
            return RetrievalMethodOutput(method="sparse", results=[], trace={"candidate_count": 0})
        query = candidate_query(request.db)
        query = apply_scope(
            query,
            knowledge_base_id=request.knowledge_base_id,
            namespace=request.namespace or request.category,
        )
        filters = []
        for term in terms:
            pattern = f"%{term}%"
            filters.extend(
                [
                    SourceDocument.title.ilike(pattern),
                    DocumentChunk.section_title.ilike(pattern),
                    DocumentChunk.content.ilike(pattern),
                ]
            )
        rows = query.filter(or_(*filters)).limit(max(request.limit * 4, request.limit)).all()
        scores = self._scorer.score(
            query=retrieval_query.original,
            documents=[
                BM25Document(
                    id=str(row.id),
                    text=" ".join(
                        [
                            row.title,
                            row.section_title or "",
                            " ".join((row.metadata_json or {}).get("section_path", [])),
                            row.content,
                        ]
                    ),
                )
                for row in rows
            ],
        )
        ranked_rows = sorted(
            rows,
            key=lambda row: scores.get(str(row.id), 0.0),
            reverse=True,
        )[: request.limit]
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
                score=round(float(scores.get(str(row.id), 0.0)), 6),
                bm25_rank=rank,
                bm25_score=round(float(scores.get(str(row.id), 0.0)), 6),
            )
            for rank, row in enumerate(ranked_rows, start=1)
            if scores.get(str(row.id), 0.0) > 0
        ]
        return RetrievalMethodOutput(
            method="sparse",
            results=results,
            trace={"candidate_count": len(results), "prefilter_count": len(rows)},
        )
