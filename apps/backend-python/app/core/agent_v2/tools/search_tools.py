from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.agent_v2.contracts import ToolCallTrace
from app.core.rag.citation_builder import CitationBuilder
from app.core.retrieval.service import RetrievalResult, RetrievalService
from app.schemas.citation import Citation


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
    ) -> tuple[list[RetrievalResult], list[Citation], ToolCallTrace]:
        if namespace is None:
            raise ValueError(
                "AgentV2 hybrid_search requires a validated namespace; use govuk_section_lookup for global fallback."
            )
        results, pipeline_trace = await self._search(
            db=db,
            query=query,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=namespace,
            namespace=namespace,
        )
        citations = self.citation_builder.build(results)
        return results, citations, ToolCallTrace(
            tool="hybrid_search",
            query=query,
            namespace=namespace,
            result_count=len(results),
            metadata={"retrieval_pipeline": pipeline_trace} if pipeline_trace else {},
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

    async def govuk_section_lookup(
        self,
        *,
        db: Session,
        query: str,
        top_k: int,
        knowledge_base_id: str | None,
        namespace: str | None,
        fallback_reason: str | None = None,
    ) -> tuple[list[RetrievalResult], list[Citation], ToolCallTrace]:
        results, pipeline_trace = await self._search(
            db=db,
            query=query,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=namespace,
            namespace=namespace,
        )
        citations = self.citation_builder.build(results)
        return results, citations, ToolCallTrace(
            tool="govuk_section_lookup",
            query=query,
            namespace=namespace,
            result_count=len(results),
            metadata={
                "scope": "global",
                "fallback_reason": fallback_reason or "scoped_evidence_insufficient",
                "retrieval_pipeline": pipeline_trace,
            },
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
