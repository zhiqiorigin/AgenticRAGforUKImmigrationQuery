from dataclasses import dataclass
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.embedding.service import get_embedding_service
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
    section_title: str | None
    content: str
    score: float


class RetrievalService:
    def __init__(self):
        self.embedding_service = get_embedding_service()
        self.reranker = RetrievalReranker()

    async def search(
        self,
        db: Session,
        query: str,
        top_k: int,
        knowledge_base_id: str | None = None,
        category: str | None = None,
        namespace: str | None = None,
    ) -> list[RetrievalResult]:
        query_embedding = await self.embedding_service.embed_query(query)

        query_obj = (
            db.query(
                DocumentChunk.id,
                DocumentChunk.document_id,
                SourceDocument.title,
                DocumentChunk.url,
                DocumentChunk.category,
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
            query_obj = query_obj.filter(DocumentChunk.category == retrieval_category)

        candidate_limit = max(top_k * 20, 100)
        rows = query_obj.order_by(text("distance")).limit(candidate_limit).all()

        reranked = [
            RetrievalResult(
                chunk_id=str(row.id),
                document_id=str(row.document_id),
                title=row.title,
                url=row.url,
                category=row.category,
                section_title=row.section_title,
                content=row.content,
                score=self.reranker.score(query=query, title=row.title, distance=row.distance),
            )
            for row in rows
        ]
        reranked.sort(key=lambda item: item.score, reverse=True)
        return reranked[:top_k]
