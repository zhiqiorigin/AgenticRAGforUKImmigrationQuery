from dataclasses import dataclass
from sqlalchemy import or_, text
from sqlalchemy.orm import Session

from app.core.embedding.service import get_embedding_service
from app.core.retrieval.bm25 import BM25Document, BM25Scorer, tokenize
from app.core.retrieval.query_expansion import expand_retrieval_query
from app.core.retrieval.reranker import RetrievalReranker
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


class RetrievalService:
    def __init__(self):
        self.embedding_service = get_embedding_service()
        self.reranker = RetrievalReranker()
        self.bm25 = BM25Scorer()

    async def search(
        self,
        db: Session,
        query: str,
        top_k: int,
        knowledge_base_id: str | None = None,
        category: str | None = None,
        namespace: str | None = None,
    ) -> list[RetrievalResult]:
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

        candidate_limit = max(top_k * 20, 100)
        vector_rows = query_obj.order_by(text("distance")).limit(candidate_limit).all()
        vector_ranks = {str(row.id): index for index, row in enumerate(vector_rows, start=1)}

        lexical_rows = []
        for lexical_category in self._lexical_candidate_categories(retrieval_category):
            lexical_rows.extend(
                self._lexical_candidate_rows(
                    db=db,
                    query=retrieval_query,
                    knowledge_base_id=knowledge_base_id,
                    retrieval_category=lexical_category,
                    limit=max(candidate_limit * 5, 500) if lexical_category else max(candidate_limit * 2, 200),
                )
            )
        rows_by_id = {str(row.id): row for row in vector_rows}
        for row in lexical_rows:
            rows_by_id.setdefault(str(row.id), row)
        rows = list(rows_by_id.values())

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
                score=self.reranker.score(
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
                ),
                vector_rank=vector_ranks.get(str(row.id)),
                bm25_rank=bm25_ranks.get(str(row.id)),
                bm25_score=bm25_scores.get(str(row.id), 0.0),
            )
            for row in rows
        ]
        reranked.sort(key=lambda item: item.score, reverse=True)
        return reranked[:top_k]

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
        return [retrieval_category, None]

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
