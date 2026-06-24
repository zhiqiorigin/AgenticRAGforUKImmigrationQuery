from dataclasses import dataclass
import re
from sqlalchemy import or_, text
from sqlalchemy.orm import Session

from app.core.embedding.service import get_embedding_service
from app.core.retrieval.bm25 import BM25Document, BM25Scorer, tokenize
from app.core.retrieval.query_expansion import expand_retrieval_query
from app.core.retrieval.reranker import RetrievalReranker
from app.core.retrieval.pipeline import RetrievalPipelineConfig
from app.core.retrieval.route_registry import DEFAULT_ROUTE_REGISTRY
from app.models.document_chunk import DocumentChunk
from app.models.source_document import SourceDocument


@dataclass
class RetrievalResult:
    chunk_id: str
    document_id: str
    title: str
    url: str
    category: str | None
    topic_name: str | None
    topic_slug: str | None
    category_path: list[str]
    section_path: list[str]
    section_title: str | None
    content: str
    score: float
    vector_rank: int | None = None
    bm25_rank: int | None = None
    bm25_score: float = 0.0


@dataclass(frozen=True)
class RetrievalSearchResponse:
    results: list[RetrievalResult]
    trace: dict


class RetrievalService:
    def __init__(self, *, pipeline_config: RetrievalPipelineConfig | None = None):
        self.embedding_service = get_embedding_service()
        self.reranker = RetrievalReranker()
        self.bm25 = BM25Scorer()
        self.pipeline_config = pipeline_config or RetrievalPipelineConfig()

    async def search(
        self,
        db: Session,
        query: str,
        top_k: int,
        knowledge_base_id: str | None = None,
        category: str | None = None,
        namespace: str | None = None,
        route_id: str | None = None,
    ) -> list[RetrievalResult]:
        response = await self.search_with_trace(
            db=db,
            query=query,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=category,
            namespace=namespace,
            route_id=route_id,
        )
        return response.results

    async def search_with_trace(
        self,
        db: Session,
        query: str,
        top_k: int,
        knowledge_base_id: str | None = None,
        category: str | None = None,
        namespace: str | None = None,
        route_id: str | None = None,
    ) -> RetrievalSearchResponse:
        retrieval_query = expand_retrieval_query(query)
        query_embedding = await self.embedding_service.embed_query(retrieval_query)

        query_obj = (
            db.query(
                DocumentChunk.id,
                DocumentChunk.document_id,
                SourceDocument.title,
                DocumentChunk.url,
                DocumentChunk.category,
                DocumentChunk.metadata_json,
                DocumentChunk.section_title,
                DocumentChunk.content,
                DocumentChunk.embedding.cosine_distance(query_embedding).label("distance"),
            )
            .join(SourceDocument, SourceDocument.id == DocumentChunk.document_id)
        )

        if knowledge_base_id:
            query_obj = query_obj.filter(DocumentChunk.knowledge_base_id == knowledge_base_id)
        retrieval_category = namespace or category
        if retrieval_category:
            query_obj = query_obj.filter(
                (DocumentChunk.category == retrieval_category)
                | (DocumentChunk.metadata_json["topic_name"].as_string() == retrieval_category)
                | (DocumentChunk.metadata_json["topic_slug"].as_string() == retrieval_category)
            )

        vector_limit = self.pipeline_config.vector_candidate_limit
        vector_rows = query_obj.order_by(text("distance")).limit(vector_limit).all()
        vector_ranks = {str(row.id): index for index, row in enumerate(vector_rows, start=1)}

        lexical_rows = []
        for lexical_category in self._lexical_candidate_categories(retrieval_category):
            lexical_rows.extend(
                self._lexical_candidate_rows(
                    db=db,
                    query=retrieval_query,
                    knowledge_base_id=knowledge_base_id,
                    retrieval_category=lexical_category,
                    limit=self.pipeline_config.bm25_candidate_limit,
                )
            )
        route_title_markers = self._route_title_markers(query, route_id=route_id)
        route_title_rows = self._route_title_candidate_rows(
            db=db,
            title_markers=route_title_markers,
            knowledge_base_id=knowledge_base_id,
            limit=min(self.pipeline_config.bm25_candidate_limit, 12),
        )
        canonical_route_id = self._normalize_route_id(route_id)
        route_identity_rows = self._route_identity_candidate_rows(
            db=db,
            route_id=canonical_route_id,
            knowledge_base_id=knowledge_base_id,
            limit=min(self.pipeline_config.bm25_candidate_limit, 12),
        )
        rows_by_id = self._merge_candidate_rows(
            vector_rows=vector_rows,
            lexical_rows=[*lexical_rows, *route_title_rows, *route_identity_rows],
        )
        rows = list(rows_by_id.values())
        route_title_ids = {str(row.id) for row in route_title_rows}
        route_identity_ids = {str(row.id) for row in route_identity_rows}

        bm25_scores = self.bm25.score(
            query=retrieval_query,
            documents=[
                BM25Document(
                    id=str(row.id),
                    text=self._build_lexical_text(
                        title=row.title,
                        category=row.category,
                        metadata=row.metadata_json or {},
                        section_title=row.section_title,
                        content=row.content,
                    ),
                )
                for row in rows
            ],
        )
        bm25_ranks = {
            chunk_id: index
            for index, (chunk_id, _) in enumerate(
                sorted(bm25_scores.items(), key=lambda item: item[1], reverse=True),
                start=1,
            )
        }

        reranked = [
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
                score=round(
                    self.reranker.score(
                        query=retrieval_query,
                        title=row.title,
                        distance=getattr(row, "distance", None),
                        vector_rank=vector_ranks.get(str(row.id)),
                        bm25_rank=bm25_ranks.get(str(row.id)),
                        bm25_score=bm25_scores.get(str(row.id), 0.0),
                        topic_name=(row.metadata_json or {}).get("topic_name"),
                        section_title=row.section_title,
                        category_path=(row.metadata_json or {}).get("category_path", []),
                        section_path=(row.metadata_json or {}).get("section_path", []),
                    )
                    + self._route_title_boost(str(row.id), route_title_ids)
                    + self._route_identity_boost(str(row.id), route_identity_ids),
                    4,
                ),
                vector_rank=vector_ranks.get(str(row.id)),
                bm25_rank=bm25_ranks.get(str(row.id)),
                bm25_score=bm25_scores.get(str(row.id), 0.0),
            )
            for row in rows
        ]
        reranked.sort(key=lambda item: item.score, reverse=True)
        result_limit = min(top_k, self.pipeline_config.rerank_limit)
        selected = reranked[:result_limit]
        selected_ids = {result.chunk_id for result in selected}
        trace = {
            "query": retrieval_query,
            "namespace": retrieval_category,
            "limits": {
                "requested_top_k": top_k,
                "vector_candidate_limit": vector_limit,
                "bm25_candidate_limit": self.pipeline_config.bm25_candidate_limit,
                "rerank_limit": self.pipeline_config.rerank_limit,
                "result_limit": result_limit,
            },
            "vector_candidates": [
                self._candidate_trace(row, stage="vector", rank=vector_ranks[str(row.id)])
                for row in vector_rows
            ],
            "bm25_candidates": [
                {
                    **self._candidate_trace(rows_by_id[chunk_id], stage="bm25", rank=rank),
                    "bm25_score": bm25_scores.get(chunk_id, 0.0),
                }
                for chunk_id, rank in sorted(bm25_ranks.items(), key=lambda item: item[1])
                if bm25_scores.get(chunk_id, 0.0) > 0
            ],
            "route_title_hints": route_title_markers,
            "route_title_candidates": [
                self._candidate_trace(row, stage="route_title", rank=rank)
                for rank, row in enumerate(route_title_rows, start=1)
            ],
            "canonical_route_id": canonical_route_id,
            "route_identity_candidates": [
                self._candidate_trace(row, stage="route_identity", rank=rank)
                for rank, row in enumerate(route_identity_rows, start=1)
            ],
            "merged_candidate_ids": list(rows_by_id),
            "reranked_candidates": [
                {
                    "chunk_id": result.chunk_id,
                    "title": result.title,
                    "url": result.url,
                    "content": result.content,
                    "score": result.score,
                    "vector_rank": result.vector_rank,
                    "bm25_rank": result.bm25_rank,
                    "bm25_score": result.bm25_score,
                    "status": "selected" if result.chunk_id in selected_ids else "rejected",
                    "reason": None if result.chunk_id in selected_ids else "outside_rerank_limit",
                }
                for result in reranked
            ],
            "selected_candidate_ids": [result.chunk_id for result in selected],
        }
        return RetrievalSearchResponse(results=selected, trace=trace)

    def _candidate_trace(self, row, *, stage: str, rank: int) -> dict:
        return {
            "chunk_id": str(row.id),
            "stage": stage,
            "rank": rank,
            "title": row.title,
            "url": row.url,
            "category": row.category,
            "topic_slug": (row.metadata_json or {}).get("topic_slug"),
            "section_title": row.section_title,
            "content": row.content,
        }

    def _merge_candidate_rows(self, *, vector_rows: list, lexical_rows: list) -> dict[str, object]:
        rows_by_id = {str(row.id): row for row in vector_rows}
        for row in lexical_rows:
            rows_by_id.setdefault(str(row.id), row)
        return rows_by_id

    def _lexical_candidate_rows(
        self,
        *,
        db: Session,
        query: str,
        knowledge_base_id: str | None,
        retrieval_category: str | None,
        limit: int,
    ):
        terms = tokenize(query)
        if not terms:
            return []

        query_obj = (
            db.query(
                DocumentChunk.id,
                DocumentChunk.document_id,
                SourceDocument.title,
                DocumentChunk.url,
                DocumentChunk.category,
                DocumentChunk.metadata_json,
                DocumentChunk.section_title,
                DocumentChunk.content,
            )
            .join(SourceDocument, SourceDocument.id == DocumentChunk.document_id)
        )
        if knowledge_base_id:
            query_obj = query_obj.filter(DocumentChunk.knowledge_base_id == knowledge_base_id)
        if retrieval_category:
            query_obj = query_obj.filter(
                (DocumentChunk.category == retrieval_category)
                | (DocumentChunk.metadata_json["topic_name"].as_string() == retrieval_category)
                | (DocumentChunk.metadata_json["topic_slug"].as_string() == retrieval_category)
            )

        term_filters = []
        for term in terms[:16]:
            pattern = f"%{term}%"
            term_filters.extend(
                [
                    SourceDocument.title.ilike(pattern),
                    DocumentChunk.section_title.ilike(pattern),
                    DocumentChunk.content.ilike(pattern),
                ]
            )
        return query_obj.filter(or_(*term_filters)).limit(limit).all()

    def _lexical_candidate_categories(self, retrieval_category: str | None) -> list[str | None]:
        if not retrieval_category:
            return [None]
        return [retrieval_category]

    def _route_title_candidate_rows(
        self,
        *,
        db: Session,
        title_markers: list[str],
        knowledge_base_id: str | None,
        limit: int,
    ):
        """Find known GOV.UK route pages across imperfect taxonomy labels."""

        if not title_markers:
            return []
        query_obj = (
            db.query(
                DocumentChunk.id,
                DocumentChunk.document_id,
                SourceDocument.title,
                DocumentChunk.url,
                DocumentChunk.category,
                DocumentChunk.metadata_json,
                DocumentChunk.section_title,
                DocumentChunk.content,
            )
            .join(SourceDocument, SourceDocument.id == DocumentChunk.document_id)
            .filter(or_(*(SourceDocument.title.ilike(f"%{marker}%") for marker in title_markers)))
        )
        if knowledge_base_id:
            query_obj = query_obj.filter(DocumentChunk.knowledge_base_id == knowledge_base_id)
        return query_obj.limit(limit).all()

    def _route_identity_candidate_rows(
        self,
        *,
        db: Session,
        route_id: str | None,
        knowledge_base_id: str | None,
        limit: int,
    ):
        """Recover exact GOV.UK route pages without opening a global semantic fallback."""

        if route_id is None:
            return []
        route_path = f"%/{route_id}%"
        query_obj = (
            db.query(
                DocumentChunk.id,
                DocumentChunk.document_id,
                SourceDocument.title,
                DocumentChunk.url,
                DocumentChunk.category,
                DocumentChunk.metadata_json,
                DocumentChunk.section_title,
                DocumentChunk.content,
            )
            .join(SourceDocument, SourceDocument.id == DocumentChunk.document_id)
            .filter(
                (DocumentChunk.url.ilike(route_path))
                | (SourceDocument.url.ilike(route_path))
            )
        )
        if knowledge_base_id:
            query_obj = query_obj.filter(DocumentChunk.knowledge_base_id == knowledge_base_id)
        return query_obj.limit(limit).all()

    def _normalize_route_id(self, route_id: str | None) -> str | None:
        if not route_id:
            return None
        normalized = route_id.strip().lower()
        if len(normalized) > 120 or re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", normalized) is None:
            return None
        return normalized

    def _route_title_markers(self, query: str, route_id: str | None = None) -> list[str]:
        return DEFAULT_ROUTE_REGISTRY.title_markers(question=query, route_id=route_id)

    def _route_title_boost(self, chunk_id: str, route_title_ids: set[str]) -> float:
        return 0.5 if chunk_id in route_title_ids else 0.0

    def _route_identity_boost(self, chunk_id: str, route_identity_ids: set[str]) -> float:
        return 0.75 if chunk_id in route_identity_ids else 0.0

    def _build_lexical_text(
        self,
        *,
        title: str,
        category: str | None,
        metadata: dict,
        section_title: str | None,
        content: str,
    ) -> str:
        return "\n".join(
            part
            for part in [
                title,
                metadata.get("topic_name") or "",
                category or "",
                " ".join(metadata.get("category_path") or []),
                " ".join(metadata.get("section_path") or []),
                section_title or "",
                content,
            ]
            if part
        )
