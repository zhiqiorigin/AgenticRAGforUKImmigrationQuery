from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.agent_v2.contracts import ToolCallTrace
from app.core.rag.citation_builder import CitationBuilder
from app.core.retrieval.service import RetrievalResult, RetrievalService
from app.schemas.citation import Citation
from app.models.document_chunk import DocumentChunk
from app.models.source_document import SourceDocument


ALLOWED_SECTIONS = {"documents", "eligibility", "fees", "process", "deadline", "exception", "next_step"}
SECTION_MARKERS = {
    "documents": ("document", "passport", "evidence", "certificate"),
    "eligibility": ("eligible", "eligibility", "who can apply", "requirement"),
    "fees": ("fee", "cost", "how much", "pay"),
    "process": ("apply", "application", "process"),
    "deadline": ("deadline", "how long", "when to apply", "within"),
    "exception": ("exception", "exempt", "unless"),
    "next_step": ("next step", "what happens next", "apply"),
}


class AgentV2SearchTools:
    def __init__(
        self,
        *,
        retrieval_service: RetrievalService | None = None,
        citation_builder: CitationBuilder | None = None,
    ):
        self.retrieval_service = retrieval_service or RetrievalService()
        self.citation_builder = citation_builder or CitationBuilder()

    async def hybrid_search(
        self,
        *,
        db: Session,
        query: str,
        top_k: int,
        knowledge_base_id: str | None,
        namespace: str | None,
        route_id: str | None = None,
    ) -> tuple[list[RetrievalResult], list[Citation], ToolCallTrace]:
        if namespace is None:
            raise ValueError(
                "AgentV2 retrieval requires a validated route namespace."
            )
        results, pipeline_trace = await self._search(
            db=db,
            query=query,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=namespace,
            namespace=namespace,
            route_id=route_id,
        )
        citations = self.citation_builder.build(results)
        return results, citations, ToolCallTrace(
            tool="hybrid_search",
            query=query,
            namespace=namespace,
            result_count=len(results),
            metadata={"retrieval_pipeline": pipeline_trace} if pipeline_trace else {},
        )

    async def route_search(self, **kwargs):
        results, citations, trace = await self.hybrid_search(**kwargs)
        return results, citations, ToolCallTrace(
            tool="route_search",
            query=trace.query,
            namespace=trace.namespace,
            result_count=trace.result_count,
            metadata=trace.metadata,
        )

    async def section_lookup(
        self,
        *,
        db: Session,
        query: str,
        top_k: int,
        knowledge_base_id: str | None,
        namespace: str,
        section: str | None,
        route_id: str | None = None,
    ) -> tuple[list[RetrievalResult], list[Citation], ToolCallTrace]:
        if section is not None and section not in ALLOWED_SECTIONS:
            raise ValueError(f"Unsupported section target: {section}")
        scoped_query = f"{section}: {query}" if section else query
        results, _, trace = await self.hybrid_search(
            db=db,
            query=scoped_query,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            namespace=namespace,
            route_id=route_id,
        )
        if section:
            results = [item for item in results if self._matches_section(item, section)]
        citations = self.citation_builder.build(results)
        return results, citations, ToolCallTrace(
            tool="section_lookup",
            query=scoped_query,
            namespace=namespace,
            result_count=len(results),
            metadata={"section": section, "retrieval_pipeline": trace.metadata.get("retrieval_pipeline", {})},
        )

    def _matches_section(self, result: RetrievalResult, section: str) -> bool:
        text = " ".join(
            [
                result.section_title or "",
                *result.section_path,
                result.content,
            ]
        ).lower()
        return any(marker in text for marker in SECTION_MARKERS[section])

    async def same_page_expand(
        self,
        *,
        db: Session,
        source_id: str,
        direction: str,
    ) -> tuple[list[RetrievalResult], list[Citation], ToolCallTrace]:
        source = db.query(DocumentChunk).filter(DocumentChunk.id == source_id).one_or_none()
        if source is None:
            return [], [], ToolCallTrace(tool="same_page_expand", query=source_id)
        query = db.query(DocumentChunk, SourceDocument.title).join(
            SourceDocument,
            SourceDocument.id == DocumentChunk.document_id,
        ).filter(DocumentChunk.document_id == source.document_id)
        if direction == "before":
            query = query.filter(DocumentChunk.chunk_index < source.chunk_index)
        elif direction == "after":
            query = query.filter(DocumentChunk.chunk_index > source.chunk_index)
        else:
            query = query.filter(DocumentChunk.chunk_index.between(source.chunk_index - 1, source.chunk_index + 1))
        rows = query.order_by(DocumentChunk.chunk_index).limit(2).all()
        results = [
            RetrievalResult(
                chunk_id=str(chunk.id),
                document_id=str(chunk.document_id),
                title=title,
                url=chunk.url,
                category=chunk.category,
                topic_name=(chunk.metadata_json or {}).get("topic_name"),
                topic_slug=(chunk.metadata_json or {}).get("topic_slug"),
                category_path=(chunk.metadata_json or {}).get("category_path", []),
                section_path=(chunk.metadata_json or {}).get("section_path", []),
                section_title=chunk.section_title,
                content=chunk.content,
                score=1.0,
            )
            for chunk, title in rows
            if str(chunk.id) != source_id
        ]
        citations = self.citation_builder.build(results)
        return results, citations, ToolCallTrace(
            tool="same_page_expand",
            query=source_id,
            namespace=source.category,
            result_count=len(results),
            metadata={"direction": direction, "document_id": str(source.document_id)},
        )

    async def vector_search(
        self,
        *,
        db: Session,
        query: str,
        top_k: int,
        knowledge_base_id: str | None,
        namespace: str | None,
    ) -> tuple[list[RetrievalResult], list[Citation], ToolCallTrace]:
        return await self.hybrid_search(
            db=db,
            query=query,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            namespace=namespace,
        )

    async def bm25_search(
        self,
        *,
        db: Session,
        query: str,
        top_k: int,
        knowledge_base_id: str | None,
        namespace: str | None,
    ) -> tuple[list[RetrievalResult], list[Citation], ToolCallTrace]:
        # RetrievalService already mixes vector candidates with lexical/BM25
        # reranking. Keep this as a compatibility alias, but do not call it as
        # a second pass unless a future pure-BM25 implementation is added.
        results, citations, trace = await self.hybrid_search(
            db=db,
            query=query,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            namespace=namespace,
        )
        return results, citations, ToolCallTrace(
            tool="bm25_search_alias_hybrid",
            query=trace.query,
            namespace=trace.namespace,
            result_count=trace.result_count,
            metadata={"alias_for": "hybrid_search"},
        )

    async def _search(self, **kwargs) -> tuple[list[RetrievalResult], dict]:
        search_with_trace = getattr(self.retrieval_service, "search_with_trace", None)
        if search_with_trace is not None:
            response = await search_with_trace(**kwargs)
            return response.results, response.trace
        return await self.retrieval_service.search(**kwargs), {}

    def citation_deduplicate(self, citations: list[Citation]) -> list[Citation]:
        deduplicated: list[Citation] = []
        seen: set[tuple[str, str | None]] = set()
        for citation in citations:
            key = (citation.url, citation.section_title)
            if key in seen:
                continue
            seen.add(key)
            deduplicated.append(citation)
        return deduplicated

    def result_deduplicate(self, results: list[RetrievalResult]) -> list[RetrievalResult]:
        deduplicated: list[RetrievalResult] = []
        seen: set[str] = set()
        for result in results:
            if result.chunk_id in seen:
                continue
            seen.add(result.chunk_id)
            deduplicated.append(result)
        return deduplicated
