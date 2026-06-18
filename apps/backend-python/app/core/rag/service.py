from functools import lru_cache
from sqlalchemy.orm import Session

from app.config import settings
from app.core.rag.evidence_guard import RAGEvidenceGuard
from app.core.llm.service import get_llm_service
from app.core.rag.citation_builder import CitationBuilder
from app.core.rag.prompts import RAG_SYSTEM_PROMPT, build_rag_prompt
from app.core.rag.route_hints import RAGRouteHintResolver
from app.core.retrieval.grounding import RetrievalGroundingAdvisor
from app.core.retrieval.service import RetrievalService
from app.domain.immigration.categories import topic_name_for_slug
from app.schemas.chat import AgentState, RAGQueryResponse


class RAGService:
    def __init__(self):
        self.retrieval_service = RetrievalService()
        self.llm_service = get_llm_service()
        self.citation_builder = CitationBuilder()
        self.grounding_advisor = RetrievalGroundingAdvisor()
        self.evidence_guard = RAGEvidenceGuard()
        self.route_hint_resolver = RAGRouteHintResolver()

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
    ) -> RAGQueryResponse:
        route_hint_resolver = getattr(self, "route_hint_resolver", RAGRouteHintResolver())
        route_hint = route_hint_resolver.resolve(question)
        effective_category = category or route_hint.category
        effective_namespace = namespace or route_hint.namespace
        results = await self.retrieval_service.search(
            db=db,
            query=question,
            top_k=top_k or settings.default_top_k,
            knowledge_base_id=knowledge_base_id,
            category=effective_category,
            namespace=effective_namespace,
        )

        if not results:
            return RAGQueryResponse(
                question=question,
                answer="I could not find enough relevant GOV.UK evidence to answer this reliably.",
                citations=[],
                retrieval_count=0,
                agent_state=AgentState(
                    mode="rag",
                    selected_topic_slug=effective_namespace or effective_category,
                    selected_topic_name=topic_name_for_slug(effective_category),
                    selected_topics=[effective_category] if effective_category else [],
                    selected_namespace=effective_namespace,
                ),
            )

        guarded = self.evidence_guard.filter(question=question, results=results)
        results = guarded.results
        citations = self.citation_builder.build(results)

        context = "\n\n".join(
            f"[{idx}] {result.title} - {result.section_title or 'Source'}\n"
            f"Topic: {result.topic_name or result.category or 'unknown'}\n"
            f"Category path: {self._format_category_path(result.category_path)}\n"
            f"Section path: {self._format_category_path(result.section_path)}\n"
            f"URL: {result.url}\n{result.content}"
            for idx, result in enumerate(results, start=1)
        )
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
        prompt = build_rag_prompt(question=question, context=context)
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
            ),
        )

    def _format_category_path(self, category_path: list[str]) -> str:
        return " > ".join(category_path) if category_path else "unknown"

@lru_cache()
def get_rag_service() -> RAGService:
    return RAGService()
