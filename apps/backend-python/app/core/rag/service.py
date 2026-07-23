from functools import lru_cache
from sqlalchemy.orm import Session

from app.config import settings
from app.core.rag.evidence_guard import RAGEvidenceGuard
from app.core.llm.service import get_llm_service
from app.core.rag.citation_builder import CitationBuilder
from app.core.rag.prompts import RAG_SYSTEM_PROMPT, build_basic_rag_prompt, build_rag_prompt
from app.core.rag.route_hints import RAGRouteHintResolver
from app.core.retrieval.grounding import RetrievalGroundingAdvisor
from app.core.retrieval.service import RetrievalService
from app.core.retrieval.pipeline import RetrievalEvidenceSelector
from app.core.retrieval.namespaces import RetrievalNamespaceRegistry
from app.domain.immigration.categories import topic_name_for_slug
from app.domain.immigration.categories import vector_namespace_for_category
from app.schemas.chat import AgentState, RAGQueryResponse


class RAGService:
    def __init__(self):
        self.retrieval_service = RetrievalService()
        self.llm_service = get_llm_service()
        self.citation_builder = CitationBuilder()
        self.grounding_advisor = RetrievalGroundingAdvisor()
        self.evidence_guard = RAGEvidenceGuard()
        self.route_hint_resolver = RAGRouteHintResolver()
        self.evidence_selector = RetrievalEvidenceSelector()
        self.namespace_registry = RetrievalNamespaceRegistry()

    async def query(
        self,
        db: Session,
        question: str,
        top_k: int | None = None,
        knowledge_base_id: str | None = None,
        category: str | None = None,
        namespace: str | None = None,
        known_facts: dict | None = None,
        prior_intent: str | None = None,
        system_prompt: str | None = None,
        output_instruction: str | None = None,
    ) -> RAGQueryResponse:
        route_hint_resolver = getattr(self, "route_hint_resolver", RAGRouteHintResolver())
        route_hint = route_hint_resolver.resolve(question)
        effective_category = category or route_hint.category
        namespace_registry = getattr(self, "namespace_registry", RetrievalNamespaceRegistry())
        effective_namespace = namespace_registry.primary(
            route_namespace=namespace or route_hint.namespace,
            category_namespace=vector_namespace_for_category(effective_category),
        )
        retrieval_response = await self.retrieval_service.search_with_trace(
            db=db,
            query=question,
            top_k=top_k or settings.default_top_k,
            knowledge_base_id=knowledge_base_id,
            category=effective_category,
            namespace=effective_namespace,
        )
        results = retrieval_response.results

        guarded = self.evidence_guard.filter(question=question, results=results)
        evidence_selector = getattr(self, "evidence_selector", RetrievalEvidenceSelector())
        results = evidence_selector.select(question=question, results=guarded.results)
        results = results[: settings.retrieval_evidence_limit]
        citations = self.citation_builder.build(results)

        context = "\n\n".join(
            f"[{idx}] {result.title} - {result.section_title or 'Source'}\n"
            f"Topic: {result.topic_name or result.category or 'unknown'}\n"
            f"Category path: {self._format_category_path(result.category_path)}\n"
            f"Section path: {self._format_category_path(result.section_path)}\n"
            f"URL: {result.url}\n{result.content}"
            for idx, result in enumerate(results, start=1)
        )
        if not context:
            context = "No relevant GOV.UK evidence was retrieved for this question."
        grounding_hints = [
            hint
            for hint in [
                guarded.hint,
                self.grounding_advisor.build_hint(question=question, results=results),
            ]
            if hint
        ]
        if grounding_hints:
            grounding_hint_text = "\n".join(grounding_hints)
            context = f"{grounding_hint_text}\n\n{context}"
        prompt_builder = build_basic_rag_prompt if output_instruction else build_rag_prompt
        prompt = prompt_builder(question=question, context=context)
        if output_instruction:
            prompt = f"{prompt}\n\nFinal response format (mandatory):\n{output_instruction}"
        answer = await self.llm_service.generate(
            prompt=prompt,
            system_prompt=system_prompt or RAG_SYSTEM_PROMPT,
        )

        return RAGQueryResponse(
            question=question,
            answer=answer,
            citations=citations,
            retrieval_count=len(citations),
            agent_state=AgentState(
                mode="rag",
                needs_clarification=False,
                selected_categories=[effective_category] if effective_category else [],
                selected_topic_slug=effective_namespace or effective_category,
                selected_topic_name=topic_name_for_slug(effective_category),
                selected_topics=[effective_category] if effective_category else [],
                selected_namespace=effective_namespace,
                retrieval_trace=[
                    {
                        "retrieval_type": "hybrid_rerank",
                        "query": question,
                        "trace": retrieval_response.trace,
                        "candidates": retrieval_response.trace.get("reranked_candidates", []),
                    }
                ],
            ),
        )

    def _format_category_path(self, category_path: list[str]) -> str:
        return " > ".join(category_path) if category_path else "unknown"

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
                mode="rag",
                selected_topic_slug=namespace or category,
                selected_topic_name=topic_name_for_slug(category),
                selected_topics=[category] if category else [],
                selected_namespace=namespace,
            ),
        )

@lru_cache()
def get_rag_service() -> RAGService:
    return RAGService()
