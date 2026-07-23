from functools import lru_cache

from sqlalchemy.orm import Session

from app.config import settings
from app.core.embedding.service import get_embedding_service
from app.core.llm.service import get_llm_service
from app.core.rag.citation_builder import CitationBuilder
from app.core.rag.prompts import RAG_BASIC_SYSTEM_PROMPT, build_basic_rag_prompt
from app.core.retrieval.service import RetrievalResult
from app.domain.immigration.categories import topic_name_for_slug
from app.models.document_chunk import DocumentChunk
from app.models.source_document import SourceDocument
from app.schemas.chat import AgentState, RAGQueryResponse


class VectorRAGService:
    """Basic retrieve-then-generate RAG using only vector similarity."""

    def __init__(self):
        self.embedding_service = get_embedding_service()
        self.llm_service = get_llm_service()
        self.citation_builder = CitationBuilder()

    async def query(
        self,
        db: Session,
        question: str,
        top_k: int | None = None,
        knowledge_base_id: str | None = None,
        category: str | None = None,
        namespace: str | None = None,
        system_prompt: str | None = None,
        output_instruction: str | None = None,
        **_: object,
    ) -> RAGQueryResponse:
        retrieval_category = namespace or category
        results = await self.search(
            db=db,
            query=question,
            top_k=top_k or settings.default_top_k,
            knowledge_base_id=knowledge_base_id,
            category=retrieval_category,
        )
        if not results:
            return self._no_evidence_response(
                question=question,
                category=category,
                namespace=namespace,
            )

        answer_results = results[: settings.retrieval_evidence_limit]
        citations = self.citation_builder.build(answer_results)
        context = "\n\n".join(
            f"[{index}] {result.title} - {result.section_title or 'Source'}\n"
            f"Topic: {result.topic_name or result.category or 'unknown'}\n"
            f"Category path: {self._format_path(result.category_path)}\n"
            f"Section path: {self._format_path(result.section_path)}\n"
            f"URL: {result.url}\n{result.content}"
            for index, result in enumerate(answer_results, start=1)
        )
        prompt = build_basic_rag_prompt(question=question, context=context)
        if output_instruction:
            prompt = f"{prompt}\n\nFinal response format (mandatory):\n{output_instruction}"
        answer = await self.llm_service.generate(
            prompt=prompt,
            system_prompt=system_prompt or RAG_BASIC_SYSTEM_PROMPT,
        )

        return RAGQueryResponse(
            question=question,
            answer=answer,
            citations=citations,
            retrieval_count=len(citations),
            agent_state=AgentState(
                mode="standard_vector_rag",
                needs_clarification=False,
                selected_categories=[category] if category else [],
                selected_topic_slug=namespace or category,
                selected_topic_name=topic_name_for_slug(category),
                selected_topics=[category] if category else [],
                selected_namespace=namespace,
                retrieval_trace=[
                    {
                        "retrieval_type": "basic_vector",
                        "query": question,
                        "candidates": [
                            {
                                "chunk_id": result.chunk_id,
                                "url": result.url,
                                "title": result.title,
                                "section_title": result.section_title,
                                "content": result.content,
                                "score": result.score,
                                "vector_rank": result.vector_rank,
                                "evidence_status": "accepted",
                                "selected_for_evidence_review": True,
                            }
                            for result in results
                        ],
                    }
                ],
            ),
        )

    async def search(
        self,
        *,
        db: Session,
        query: str,
        top_k: int,
        knowledge_base_id: str | None = None,
        category: str | None = None,
    ) -> list[RetrievalResult]:
        query_embedding = await self.embedding_service.embed_query(query)
        distance = DocumentChunk.embedding.cosine_distance(query_embedding).label("distance")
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
                distance,
            )
            .join(SourceDocument, SourceDocument.id == DocumentChunk.document_id)
        )
        if knowledge_base_id:
            query_obj = query_obj.filter(DocumentChunk.knowledge_base_id == knowledge_base_id)
        if category:
            query_obj = query_obj.filter(
                (DocumentChunk.category == category)
                | (DocumentChunk.metadata_json["topic_name"].as_string() == category)
                | (DocumentChunk.metadata_json["topic_slug"].as_string() == category)
            )

        rows = query_obj.order_by(distance).limit(top_k).all()
        return [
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
                score=self._similarity_score(row.distance),
                vector_rank=index,
            )
            for index, row in enumerate(rows, start=1)
        ]

    def _similarity_score(self, distance: float | None) -> float:
        if distance is None:
            return 0.0
        return round(max(-1.0, min(1.0, 1.0 - float(distance))), 4)

    def _format_path(self, path: list[str]) -> str:
        return " > ".join(path) if path else "unknown"

    def _no_evidence_response(
        self,
        *,
        question: str,
        category: str | None,
        namespace: str | None,
    ) -> RAGQueryResponse:
        return RAGQueryResponse(
            question=question,
            answer="I could not find enough relevant GOV.UK evidence to answer this reliably.",
            citations=[],
            retrieval_count=0,
            agent_state=AgentState(
                mode="standard_vector_rag",
                selected_topic_slug=namespace or category,
                selected_topic_name=topic_name_for_slug(category),
                selected_topics=[category] if category else [],
                selected_namespace=namespace,
            ),
        )


@lru_cache()
def get_vector_rag_service() -> VectorRAGService:
    return VectorRAGService()
