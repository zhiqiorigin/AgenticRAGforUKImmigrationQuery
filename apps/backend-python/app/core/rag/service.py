from functools import lru_cache
from sqlalchemy.orm import Session

from app.config import settings
from app.core.llm.service import get_llm_service
from app.core.rag.citation_builder import CitationBuilder
from app.core.rag.prompts import RAG_SYSTEM_PROMPT, build_rag_prompt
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
        results = await self.retrieval_service.search(
            db=db,
            query=question,
            top_k=top_k or settings.default_top_k,
            knowledge_base_id=knowledge_base_id,
            category=category,
            namespace=namespace,
        )

        citations = self.citation_builder.build(results)
        if not results:
            return RAGQueryResponse(
                question=question,
                answer="I could not find enough relevant GOV.UK evidence to answer this reliably.",
                citations=[],
                retrieval_count=0,
                agent_state=AgentState(
                    mode="rag",
                    selected_topic_slug=category,
                    selected_topic_name=topic_name_for_slug(category),
                    selected_topics=[category] if category else [],
                ),
            )

        context = "\n\n".join(
            f"[{idx}] {result.title} - {result.section_title or 'Source'}\n"
            f"Topic: {result.topic_name or result.category or 'unknown'}\n"
            f"Category path: {self._format_category_path(result.category_path)}\n"
            f"Section path: {self._format_category_path(result.section_path)}\n"
            f"URL: {result.url}\n{result.content}"
            for idx, result in enumerate(results, start=1)
        )
        grounding_hint = self.grounding_advisor.build_hint(question=question, results=results)
        if grounding_hint:
            context = f"{grounding_hint}\n\n{context}"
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
                selected_categories=[category] if category else [],
                selected_topic_slug=category,
                selected_topic_name=topic_name_for_slug(category),
                selected_topics=[category] if category else [],
                selected_namespace=namespace,
            ),
        )

    def _format_category_path(self, category_path: list[str]) -> str:
        return " > ".join(category_path) if category_path else "unknown"

@lru_cache()
def get_rag_service() -> RAGService:
    return RAGService()
