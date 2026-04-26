from dataclasses import dataclass
import re
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.embedding.service import get_embedding_service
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
                score=round(
                    1 - float(row.distance) + self._title_boost(query, row.title),
                    4,
                ),
            )
            for row in rows
        ]
        reranked.sort(key=lambda item: item.score, reverse=True)
        return reranked[:top_k]

    def _title_boost(self, query: str, title: str) -> float:
        query_tokens = self._tokens(query)
        title_tokens = set(self._tokens(title))
        if not query_tokens or not title_tokens:
            return 0.0

        normalized_query_raw = query.lower()
        normalized_title_raw = title.lower()

        overlap = sum(1 for token in query_tokens if token in title_tokens)
        boost = min(overlap * 0.025, 0.12)

        normalized_query = " ".join(query_tokens)
        normalized_title = " ".join(self._tokens(title))
        for first, second in zip(query_tokens, query_tokens[1:]):
            phrase = f"{first} {second}"
            if phrase in normalized_title and phrase in normalized_query:
                boost += 0.05

        boost += self._visa_phrase_boost(normalized_query_raw, normalized_title_raw)
        return min(boost, 0.2)

    def _visa_phrase_boost(self, query: str, title: str) -> float:
        phrase_pairs = [
            ("family visa", "family visa"),
            ("student visa", "student visa"),
            ("skilled worker", "skilled worker"),
            ("seasonal worker", "seasonal worker"),
            ("standard visitor", "standard visitor"),
            ("visitor visa", "standard visitor"),
        ]
        boost = 0.0
        for query_phrase, title_phrase in phrase_pairs:
            if query_phrase in query and title_phrase in title:
                boost += 0.15

        if "family visa" in query and "family permit" in title:
            boost -= 0.08

        return boost

    def _tokens(self, value: str) -> list[str]:
        stopwords = {"what", "with", "visa", "the", "and", "for", "can", "need", "does", "apply"}
        tokens = re.findall(r"[a-z0-9]+", value.lower())
        return [token for token in tokens if len(token) >= 4 and token not in stopwords]
