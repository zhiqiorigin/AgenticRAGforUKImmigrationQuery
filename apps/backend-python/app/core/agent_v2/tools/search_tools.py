from __future__ import annotations

import re

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.agent_v2.contracts import RetrievalProfile, ToolCallTrace
from app.core.rag.citation_builder import CitationBuilder
from app.core.retrieval.service import RetrievalResult, RetrievalService
from app.models.document_chunk import DocumentChunk
from app.models.source_document import SourceDocument
from app.schemas.citation import Citation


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
        allow_global_fallback: bool = False,
        retrieval_profile: RetrievalProfile | None = None,
    ) -> tuple[list[RetrievalResult], list[Citation], ToolCallTrace]:
        if namespace is None and not allow_global_fallback:
            raise ValueError(
                "AgentV2 retrieval requires a validated GOV.UK topic retrieval namespace."
            )
        results, pipeline_trace = await self._search(
            db=db,
            query=query,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=namespace,
            namespace=namespace,
            route_id=route_id,
            retrieval_profile=retrieval_profile,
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
        allow_global_fallback = bool(kwargs.pop("allow_global_fallback", False))
        results, citations, trace = await self.hybrid_search(
            **kwargs,
            allow_global_fallback=allow_global_fallback,
        )
        if allow_global_fallback and kwargs.get("namespace") is not None:
            global_results, global_citations, global_trace = await self.hybrid_search(
                **(kwargs | {"namespace": None}),
                allow_global_fallback=True,
            )
            fused_results = self.fuse_results([*results, *global_results])
            expanded_results = self.with_route_family_supplements(
                db=kwargs.get("db"),
                query=kwargs.get("query", ""),
                results=fused_results,
                top_k=kwargs.get("top_k", len(fused_results)),
                knowledge_base_id=kwargs.get("knowledge_base_id"),
                namespace=kwargs.get("namespace"),
                route_id=kwargs.get("route_id"),
            )
            expanded_citations = self.citation_builder.build(expanded_results)
            fused_citations = self.citations_for_results(
                results=expanded_results,
                citations=[*citations, *global_citations, *expanded_citations],
            )
            return expanded_results, fused_citations, ToolCallTrace(
                tool="route_search",
                query=trace.query,
                namespace=trace.namespace,
                result_count=len(expanded_results),
                metadata={
                    "retrieval_pipeline": {
                        "scoped": trace.metadata.get("retrieval_pipeline", {}),
                        "global_fallback": global_trace.metadata.get("retrieval_pipeline", {}),
                    },
                    "global_fallback_used": True,
                    "scoped_result_count": trace.result_count,
                    "global_result_count": global_trace.result_count,
                    "route_family_supplement_count": max(0, len(expanded_results) - len(fused_results)),
                },
            )
        expanded_results = self.with_route_family_supplements(
            db=kwargs.get("db"),
            query=kwargs.get("query", ""),
            results=results,
            top_k=kwargs.get("top_k", len(results)),
            knowledge_base_id=kwargs.get("knowledge_base_id"),
            namespace=kwargs.get("namespace"),
            route_id=kwargs.get("route_id"),
        )
        expanded_citations = self.citation_builder.build(expanded_results)
        return expanded_results, self.citations_for_results(
            results=expanded_results,
            citations=[*citations, *expanded_citations],
        ), ToolCallTrace(
            tool="route_search",
            query=trace.query,
            namespace=trace.namespace,
            result_count=len(expanded_results),
            metadata={
                **trace.metadata,
                "route_family_supplement_count": max(0, len(expanded_results) - len(results)),
            },
        )

    def with_route_family_supplements(
        self,
        *,
        db: Session | None,
        query: str,
        results: list[RetrievalResult],
        top_k: int,
        knowledge_base_id: str | None,
        namespace: str | None,
        route_id: str | None,
    ) -> list[RetrievalResult]:
        supplements = self.route_family_supplements(
            db=db,
            query=query,
            existing=results,
            limit=min(max(top_k, 1), 6),
            knowledge_base_id=knowledge_base_id,
            namespace=namespace,
            route_id=route_id,
        )
        if not supplements:
            return results
        return self.fuse_results([*results, *supplements])

    def route_family_supplements(
        self,
        *,
        db: Session | None,
        query: str,
        existing: list[RetrievalResult],
        limit: int,
        knowledge_base_id: str | None,
        namespace: str | None,
        route_id: str | None,
    ) -> list[RetrievalResult]:
        """Add high-overlap chunks from the same GOV.UK route family.

        This mirrors parent/recursive retrieval: initial retrieval can match a
        small chunk, then generation receives nearby route-page evidence that
        covers sibling conditions on the same canonical GOV.UK route.
        """

        if db is None or limit <= 0 or not self._valid_route_id(route_id):
            return []
        existing_ids = {item.chunk_id for item in existing}
        query_terms = self._terms(query)
        if not query_terms:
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
                DocumentChunk.chunk_index,
            )
            .join(SourceDocument, SourceDocument.id == DocumentChunk.document_id)
            .filter((DocumentChunk.url.ilike(route_path)) | (SourceDocument.url.ilike(route_path)))
        )
        if knowledge_base_id:
            query_obj = query_obj.filter(DocumentChunk.knowledge_base_id == knowledge_base_id)
        if namespace:
            query_obj = query_obj.filter(
                (DocumentChunk.category == namespace)
                | (DocumentChunk.metadata_json["topic_name"].as_string() == namespace)
                | (DocumentChunk.metadata_json["topic_slug"].as_string() == namespace)
            )
        term_filters = []
        for term in list(query_terms)[:12]:
            pattern = f"%{term}%"
            term_filters.extend(
                [
                    SourceDocument.title.ilike(pattern),
                    DocumentChunk.section_title.ilike(pattern),
                    DocumentChunk.content.ilike(pattern),
                ]
            )
        rows = query_obj.filter(or_(*term_filters)).order_by(DocumentChunk.url, DocumentChunk.chunk_index).limit(80).all()
        ranked = []
        for row in rows:
            chunk_id = str(row.id)
            if chunk_id in existing_ids:
                continue
            metadata = row.metadata_json or {}
            text = " ".join(
                [
                    row.title,
                    row.url,
                    row.section_title or "",
                    row.content,
                    " ".join(metadata.get("section_path") or []),
                ]
            )
            overlap = query_terms & self._terms(text)
            if not overlap:
                continue
            score = 0.85 + min(len(overlap) * 0.2, 1.0) + self._route_url_score(str(row.url), route_id)
            ranked.append(
                (
                    score,
                    RetrievalResult(
                        chunk_id=chunk_id,
                        document_id=str(row.document_id),
                        title=row.title,
                        url=row.url,
                        category=row.category,
                        topic_name=metadata.get("topic_name"),
                        topic_slug=metadata.get("topic_slug"),
                        category_path=metadata.get("category_path", []),
                        section_path=metadata.get("section_path", []),
                        section_title=row.section_title,
                        content=row.content,
                        score=round(score, 4),
                    ),
                )
            )
        ranked.sort(key=lambda item: item[0], reverse=True)
        return [item for _, item in ranked[:limit]]

    def _valid_route_id(self, route_id: str | None) -> bool:
        return bool(route_id and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", route_id))

    def _route_url_score(self, url: str, route_id: str | None) -> float:
        normalized = (url or "").split("?", 1)[0].rstrip("/").lower()
        if route_id and normalized == f"https://www.gov.uk/{route_id}":
            return 0.45
        if route_id and f"/{route_id}/" in normalized:
            return 0.3
        return 0.0

    def _terms(self, value: str) -> set[str]:
        stopwords = {
            "about", "apply", "can", "does", "for", "from", "have", "need",
            "route", "the", "this", "uk", "visa", "what", "when", "with",
            "you", "your",
        }
        return {
            token
            for token in re.findall(r"[a-z0-9]+", value.lower())
            if len(token) >= 3 and token not in stopwords
        }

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
        retrieval_profile: RetrievalProfile | None = None,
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
            retrieval_profile=retrieval_profile,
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

    def fuse_results(self, results: list[RetrievalResult]) -> list[RetrievalResult]:
        """Deduplicate multi-query retrieval by strongest evidence score.

        Agentic retrieval can call the same hybrid reranker with the original
        question, a rewrite, and targeted evidence queries. Simple append-order
        deduplication lets the first query permanently set both order and score.
        For multi-query retrieval, keep the strongest version of a chunk and
        globally sort the fused evidence before evidence review.
        """

        best_by_id: dict[str, RetrievalResult] = {}
        first_seen: dict[str, int] = {}
        for index, result in enumerate(results):
            first_seen.setdefault(result.chunk_id, index)
            current = best_by_id.get(result.chunk_id)
            if current is None or result.score > current.score:
                best_by_id[result.chunk_id] = result
        return sorted(
            best_by_id.values(),
            key=lambda result: (result.score, -first_seen[result.chunk_id]),
            reverse=True,
        )

    def fuse_ranked_results(
        self,
        ranked_lists: list[list[RetrievalResult]],
        *,
        limit: int | None = None,
        constant: int = 60,
    ) -> list[RetrievalResult]:
        """Fuse separate query rankings without comparing raw reranker scores.

        The returned result keeps its strongest original score for downstream
        evidence policies; reciprocal-rank scores determine ordering only.
        """

        non_empty = [items for items in ranked_lists if items]
        if not non_empty:
            return []
        if len(non_empty) == 1:
            return self.result_deduplicate(non_empty[0])[:limit]
        rrf_scores: dict[str, float] = {}
        strongest: dict[str, RetrievalResult] = {}
        first_seen: dict[str, tuple[int, int]] = {}
        for list_index, items in enumerate(non_empty):
            for rank, item in enumerate(items, start=1):
                rrf_scores[item.chunk_id] = rrf_scores.get(item.chunk_id, 0.0) + 1.0 / (
                    constant + rank
                )
                first_seen.setdefault(item.chunk_id, (list_index, rank))
                current = strongest.get(item.chunk_id)
                if current is None or item.score > current.score:
                    strongest[item.chunk_id] = item
        ordered_ids = sorted(
            rrf_scores,
            key=lambda chunk_id: (-rrf_scores[chunk_id], first_seen[chunk_id]),
        )
        selected = ordered_ids if limit is None else ordered_ids[:limit]
        return [strongest[chunk_id] for chunk_id in selected]

    def citations_for_results(
        self,
        *,
        results: list[RetrievalResult],
        citations: list[Citation],
    ) -> list[Citation]:
        """Return deduplicated citations ordered by fused candidate order."""

        by_source_id = {citation.source_id: citation for citation in self.citation_deduplicate(citations)}
        ordered = [by_source_id[result.chunk_id] for result in results if result.chunk_id in by_source_id]
        if len(ordered) == len(by_source_id):
            return ordered
        seen = {citation.source_id for citation in ordered}
        ordered.extend(citation for citation in by_source_id.values() if citation.source_id not in seen)
        return ordered
