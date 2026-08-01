from dataclasses import dataclass
import re
from sqlalchemy import and_, or_, text
from sqlalchemy.orm import Session

from app.core.embedding.service import get_embedding_service
from app.core.retrieval.bm25 import BM25Document, BM25Scorer, tokenize
from app.core.retrieval.query_expansion import build_retrieval_query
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
        retrieval_profile: object | None = None,
    ) -> list[RetrievalResult]:
        response = await self.search_with_trace(
            db=db,
            query=query,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=category,
            namespace=namespace,
            route_id=route_id,
            retrieval_profile=retrieval_profile,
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
        retrieval_profile: object | None = None,
    ) -> RetrievalSearchResponse:
        retrieval_query = build_retrieval_query(query)
        # Preserve the user's exact intent for semantic retrieval and final
        # relevance scoring. Expansion is recall-only and may contain many
        # broad route terms that would otherwise swamp section-level intent.
        query_embedding = await self.embedding_service.embed_query(retrieval_query.original)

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

        vector_limit = self._profile_limit(
            retrieval_profile,
            "vector_candidate_limit",
            self.pipeline_config.vector_candidate_limit,
        )
        vector_rows = query_obj.order_by(text("distance")).limit(vector_limit).all()
        vector_ranks = {str(row.id): index for index, row in enumerate(vector_rows, start=1)}

        lexical_rows = []
        for lexical_category in self._lexical_candidate_categories(retrieval_category):
            lexical_rows.extend(
                self._lexical_candidate_rows(
                    db=db,
                    query=retrieval_query.expanded,
                    knowledge_base_id=knowledge_base_id,
                    retrieval_category=lexical_category,
                    limit=self.pipeline_config.bm25_candidate_limit,
                    retrieval_profile=retrieval_profile,
                )
            )
        lexical_candidate_ids = {str(row.id) for row in lexical_rows}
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
        constraint_rows = self._constraint_candidate_rows(
            db=db,
            query=retrieval_query.original,
            route_id=canonical_route_id,
            knowledge_base_id=knowledge_base_id,
            limit=min(self.pipeline_config.bm25_candidate_limit, 12),
        )
        rows_by_id = self._merge_candidate_rows(
            vector_rows=vector_rows,
            lexical_rows=[*lexical_rows, *route_title_rows, *route_identity_rows, *constraint_rows],
        )
        rows = list(rows_by_id.values())
        route_title_ids = {str(row.id) for row in route_title_rows}
        route_identity_ids = {str(row.id) for row in route_identity_rows}
        constraint_ids = {str(row.id) for row in constraint_rows}

        bm25_scores = self.bm25.score(
            query=retrieval_query.original,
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
                        query=retrieval_query.original,
                        title=row.title,
                        distance=getattr(row, "distance", None),
                        vector_rank=vector_ranks.get(str(row.id)),
                        bm25_rank=bm25_ranks.get(str(row.id)),
                        bm25_score=bm25_scores.get(str(row.id), 0.0),
                        topic_name=(row.metadata_json or {}).get("topic_name"),
                        section_title=row.section_title,
                        category_path=(row.metadata_json or {}).get("category_path", []),
                        section_path=(row.metadata_json or {}).get("section_path", []),
                        content=row.content,
                        retrieval_profile=retrieval_profile,
                    )
                    + self._route_title_boost(str(row.id), route_title_ids)
                    + self._route_identity_boost(str(row.id), route_identity_ids)
                    + self._weighted_constraint_candidate_boost(
                        str(row.id),
                        constraint_ids,
                        retrieval_profile,
                    )
                    + self._constraint_boost(
                        query=retrieval_query.original,
                        title=row.title,
                        url=row.url,
                        section_title=row.section_title,
                        content=row.content,
                    ),
                    4,
                ),
                vector_rank=vector_ranks.get(str(row.id)),
                bm25_rank=bm25_ranks.get(str(row.id)),
                bm25_score=bm25_scores.get(str(row.id), 0.0),
            )
            for row in rows
        ]
        reranked.sort(key=lambda item: item.score, reverse=True)
        rerank_limit = self._profile_limit(
            retrieval_profile,
            "rerank_limit",
            self.pipeline_config.rerank_limit,
        )
        result_limit = min(top_k, rerank_limit)
        gate_pass_by_id = {
            result.chunk_id: self._passes_final_candidate_gate(
                result=result,
                route_id=canonical_route_id,
                constraint_ids=constraint_ids,
            )
            for result in reranked
        }
        rerank_window = reranked[:rerank_limit]
        selected = self._select_from_rerank_window(
            reranked=reranked,
            gate_pass_by_id=gate_pass_by_id,
            result_limit=result_limit,
            rerank_limit=rerank_limit,
        )
        selected_ids = {result.chunk_id for result in selected}
        trace = {
            "query": retrieval_query.original,
            "expanded_candidate_query": retrieval_query.expanded,
            "namespace": retrieval_category,
            "limits": {
                "requested_top_k": top_k,
                "vector_candidate_limit": vector_limit,
                "bm25_candidate_limit": self._profile_limit(
                    retrieval_profile,
                    "bm25_candidate_limit",
                    self.pipeline_config.bm25_candidate_limit,
                ),
                "rerank_limit": self._profile_limit(
                    retrieval_profile,
                    "rerank_limit",
                    self.pipeline_config.rerank_limit,
                ),
                "result_limit": result_limit,
            },
            "retrieval_profile": self._profile_trace(retrieval_profile),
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
                if chunk_id in lexical_candidate_ids and bm25_scores.get(chunk_id, 0.0) > 0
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
            "constraint_candidates": [
                self._candidate_trace(row, stage="constraint", rank=rank)
                for rank, row in enumerate(constraint_rows, start=1)
            ],
            "merged_candidate_ids": list(rows_by_id),
            "rerank_window_candidate_ids": [result.chunk_id for result in rerank_window],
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
                    "reason": (
                        None
                        if result.chunk_id in selected_ids
                        else "weak_dense_and_lexical_rank"
                        if not gate_pass_by_id[result.chunk_id]
                        else "outside_rerank_limit"
                    ),
                }
                for result in reranked
            ],
            "selected_candidate_ids": [result.chunk_id for result in selected],
        }
        return RetrievalSearchResponse(results=selected, trace=trace)

    @staticmethod
    def _select_from_rerank_window(
        *,
        reranked: list[RetrievalResult],
        gate_pass_by_id: dict[str, bool],
        result_limit: int,
        rerank_limit: int,
    ) -> list[RetrievalResult]:
        """Select only from the bounded rerank window; never backfill from lower ranks."""
        return [
            result
            for result in reranked[:rerank_limit]
            if gate_pass_by_id[result.chunk_id]
        ][:result_limit]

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
        retrieval_profile: object | None = None,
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
        candidate_limit = self._profile_limit(
            retrieval_profile,
            "bm25_candidate_limit",
            limit,
        )
        prefilter_limit = max(candidate_limit * 12, 200)
        prefilter_rows = query_obj.filter(or_(*term_filters)).limit(prefilter_limit).all()
        return self._rank_lexical_candidate_rows(
            query=query,
            rows=prefilter_rows,
            limit=candidate_limit,
        )

    def _rank_lexical_candidate_rows(self, *, query: str, rows: list, limit: int) -> list:
        if limit <= 0 or not rows:
            return []

        scores = self.bm25.score(
            query=query,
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
        ranked = sorted(
            enumerate(rows),
            key=lambda item: (scores.get(str(item[1].id), 0.0), -item[0]),
            reverse=True,
        )
        return [
            row
            for _, row in ranked
            if scores.get(str(row.id), 0.0) > 0
        ][:limit]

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

    def _constraint_candidate_rows(
        self,
        *,
        db: Session,
        query: str,
        route_id: str | None,
        knowledge_base_id: str | None,
        limit: int,
    ):
        normalized_query = query.lower()
        filters = []
        if (
            route_id == "skilled-worker-visa"
            and "switch" in normalized_query
            and any(term in normalized_query for term in ["visitor", "visit visa", "standard visitor"])
        ):
            filters.append(
                and_(
                    DocumentChunk.url.ilike("%/skilled-worker-visa/switch-to-this-visa%"),
                    or_(
                        DocumentChunk.content.ilike("%visit visa%"),
                        DocumentChunk.content.ilike("%visitor visa%"),
                        DocumentChunk.content.ilike("%standard visitor%"),
                    ),
                    or_(
                        DocumentChunk.content.ilike("%cannot apply%"),
                        DocumentChunk.content.ilike("%not be able to apply%"),
                        DocumentChunk.content.ilike("%must leave%"),
                    ),
                )
            )
        if any(term in normalized_query for term in ["egate", "egates", "border control", "passport control"]):
            filters.append(
                and_(
                    DocumentChunk.url.ilike("%/uk-border-control%"),
                    or_(
                        DocumentChunk.section_title.ilike("%border control%"),
                        DocumentChunk.content.ilike("%border control%"),
                        DocumentChunk.content.ilike("%eGate%"),
                        DocumentChunk.content.ilike("%passport%"),
                        DocumentChunk.content.ilike("%identity document%"),
                    ),
                )
            )
        if any(term in normalized_query for term in ["private medical treatment", "medical treatment", "medical reasons"]):
            filters.append(
                and_(
                    DocumentChunk.url.ilike("%/standard-visitor/visit-for-medical-reasons%"),
                    or_(
                        DocumentChunk.content.ilike("%private medical treatment%"),
                        DocumentChunk.content.ilike("%medical treatment%"),
                        DocumentChunk.section_title.ilike("%medical%"),
                    ),
                )
            )
        if route_id == "child-study-visa" and any(
            term in normalized_query for term in ["age", "years old", "between", "youngest", "oldest"]
        ):
            filters.append(
                and_(
                    DocumentChunk.url.ilike("%/child-study-visa"),
                    or_(
                        DocumentChunk.content.ilike("%between%years old%"),
                        DocumentChunk.content.ilike("%aged between%"),
                    ),
                )
            )
        if route_id == "uk-family-visa" and any(
            term in normalized_query
            for term in ["fiancé", "fiance", "fiancée", "fiancee", "proposed civil partner"]
        ):
            filters.append(
                and_(
                    DocumentChunk.url.ilike("%/uk-family-visa/partner%"),
                    or_(
                        DocumentChunk.content.ilike("%marry%"),
                        DocumentChunk.content.ilike("%civil partnership%"),
                        DocumentChunk.content.ilike("%proposed civil partner%"),
                    ),
                )
            )
        if (
            ("eu settlement scheme" in normalized_query or "pre-settled" in normalized_query or "settled status" in normalized_query)
            and "family permit" not in normalized_query
        ):
            euss_route = DocumentChunk.url.ilike("%/settled-status-eu-citizens-families%")
            if any(term in normalized_query for term in ["deadline", "30 june 2021", "late", "reasonable grounds"]):
                filters.append(
                    and_(
                        euss_route,
                        or_(
                            DocumentChunk.content.ilike("%30 June 2021%"),
                            DocumentChunk.content.ilike("%reasonable grounds%"),
                            DocumentChunk.content.ilike("%deadline does not apply%"),
                            DocumentChunk.content.ilike("%still apply%"),
                        ),
                    )
                )
            else:
                filters.append(euss_route)
        if "right to work" in normalized_query or "prove right to work" in normalized_query:
            filters.append(
                and_(
                    DocumentChunk.url.ilike("%/prove-right-to-work%"),
                    or_(
                        DocumentChunk.content.ilike("%share code%"),
                        DocumentChunk.content.ilike("%British passport%"),
                        DocumentChunk.content.ilike("%Irish passport%"),
                        DocumentChunk.content.ilike("%current or expired%"),
                        DocumentChunk.content.ilike("%eligible immigration documents%"),
                    ),
                )
            )
        if any(term in normalized_query for term in ["immigration health surcharge", " ihs ", "health surcharge"]):
            filters.append(
                and_(
                    DocumentChunk.url.ilike("%/healthcare-immigration-application/how-much-pay%"),
                    or_(
                        DocumentChunk.section_title.ilike("%how much%"),
                        DocumentChunk.content.ilike("%per year%"),
                        DocumentChunk.content.ilike("%student%"),
                        DocumentChunk.content.ilike("%immigration health surcharge%"),
                    ),
                )
            )
        if "right of abode" in normalized_query:
            filters.append(DocumentChunk.url.ilike("%/right-of-abode%"))
        if not filters:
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
            .filter(or_(*filters))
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

    def _constraint_candidate_boost(self, chunk_id: str, constraint_ids: set[str]) -> float:
        return 1.0 if chunk_id in constraint_ids else 0.0

    def _weighted_constraint_candidate_boost(
        self,
        chunk_id: str,
        constraint_ids: set[str],
        retrieval_profile: object | None,
    ) -> float:
        base = self._constraint_candidate_boost(chunk_id, constraint_ids)
        if base == 0.0:
            return 0.0
        return base + self._profile_weight(retrieval_profile, "constraint_weight", 0.0)

    def _profile_limit(self, retrieval_profile: object | None, name: str, fallback: int) -> int:
        value = getattr(retrieval_profile, name, fallback)
        try:
            return max(1, int(value))
        except (TypeError, ValueError):
            return fallback

    def _profile_weight(self, retrieval_profile: object | None, name: str, fallback: float) -> float:
        value = getattr(retrieval_profile, name, fallback)
        try:
            return float(value)
        except (TypeError, ValueError):
            return fallback

    def _profile_trace(self, retrieval_profile: object | None) -> dict | None:
        if retrieval_profile is None:
            return None
        return {
            "name": getattr(retrieval_profile, "name", None),
            "vector_weight": getattr(retrieval_profile, "vector_weight", None),
            "bm25_weight": getattr(retrieval_profile, "bm25_weight", None),
            "rrf_weight": getattr(retrieval_profile, "rrf_weight", None),
            "metadata_weight": getattr(retrieval_profile, "metadata_weight", None),
            "passage_weight": getattr(retrieval_profile, "passage_weight", None),
            "constraint_weight": getattr(retrieval_profile, "constraint_weight", None),
            "vector_candidate_limit": getattr(retrieval_profile, "vector_candidate_limit", None),
            "bm25_candidate_limit": getattr(retrieval_profile, "bm25_candidate_limit", None),
            "rerank_limit": getattr(retrieval_profile, "rerank_limit", None),
        }

    def _passes_final_candidate_gate(
        self,
        *,
        result: RetrievalResult,
        route_id: str | None,
        constraint_ids: set[str],
    ) -> bool:
        """Prevent route/metadata boosts from selecting weak retrieval matches."""

        if result.chunk_id in constraint_ids:
            return True
        if result.vector_rank is not None and result.vector_rank <= 20:
            return True
        if result.bm25_rank is not None and result.bm25_rank <= 15:
            return True
        return self._is_exact_route_url(result.url, route_id)

    def _is_exact_route_url(self, url: str, route_id: str | None) -> bool:
        if not route_id:
            return False
        normalized = (url or "").split("?", 1)[0].rstrip("/").lower()
        return normalized == f"https://www.gov.uk/{route_id}"

    def _constraint_boost(
        self,
        *,
        query: str,
        title: str,
        url: str,
        section_title: str | None,
        content: str,
    ) -> float:
        query_text = query.lower()
        evidence_text = " ".join([title, url, section_title or "", content]).lower()
        boost = 0.0

        if (
            "skilled worker" in query_text
            and "switch" in query_text
            and any(term in query_text for term in ["visitor", "visit visa", "standard visitor"])
        ):
            if "/skilled-worker-visa/switch-to-this-visa" in evidence_text:
                boost += 0.35
            if any(term in evidence_text for term in ["visit visa", "visitor visa", "standard visitor"]) and any(
                term in evidence_text for term in ["cannot apply", "not be able to apply", "must leave"]
            ):
                boost += 1.2
            if "apply to switch to a skilled worker visa" in evidence_text and not any(
                term in evidence_text for term in ["visit visa", "visitor visa", "standard visitor", "cannot apply"]
            ):
                boost -= 0.45

        if any(term in query_text for term in ["egate", "egates", "border control", "passport control"]):
            if any(term in evidence_text for term in ["/uk-border-control", "at border control", "border control"]):
                boost += 0.75
            if "egate" in query_text and "egate" in evidence_text:
                boost += 0.45
            if any(term in evidence_text for term in ["/evisa", "travel with your evisa", "visitor in transit"]):
                boost -= 0.8

        if any(term in query_text for term in ["immigration health surcharge", " ihs ", "health surcharge"]):
            if "/healthcare-immigration-application/how-much-pay" in evidence_text:
                boost += 1.0
            if any(term in evidence_text for term in ["how much you have to pay", "per year"]) and any(
                term in evidence_text for term in ["student", "immigration health surcharge", "health surcharge"]
            ):
                boost += 0.55
            if "refund" in evidence_text and not any(term in query_text for term in ["refund", "refunded"]):
                boost -= 0.75

        if "right of abode" in query_text:
            if "/right-of-abode" in evidence_text:
                boost += 1.0
            if "certificate of entitlement" in evidence_text:
                boost += 0.35
            if any(term in evidence_text for term in ["british national overseas", "bno", "uk ancestry visa"]):
                boost -= 0.55

        return boost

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
