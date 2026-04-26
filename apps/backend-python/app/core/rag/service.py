from functools import lru_cache
from sqlalchemy.orm import Session

from app.config import settings
from app.core.llm.service import get_llm_service
from app.core.rag.citation_builder import CitationBuilder
from app.core.rag.prompts import RAG_SYSTEM_PROMPT, build_rag_prompt
from app.core.retrieval.service import RetrievalService
from app.schemas.chat import AgentState, RAGQueryResponse


class RAGService:
    def __init__(self):
        self.retrieval_service = RetrievalService()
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
                agent_state=AgentState(mode="rag"),
            )

        context = "\n\n".join(
            f"[{idx}] {result.title} - {result.section_title or 'Source'}\n"
            f"URL: {result.url}\n{result.content}"
            for idx, result in enumerate(results, start=1)
        )
        grounding_hint = self._build_grounding_hint(question=question, context=context)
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
                selected_namespace=namespace,
            ),
        )

    def _build_grounding_hint(self, question: str, context: str) -> str:
        normalized_question = question.lower()
        normalized_context = context.lower()

        is_family_partner_fee = (
            "family visa" in normalized_question
            and any(term in normalized_question for term in ["spouse", "partner"])
            and any(term in normalized_question for term in ["outside the uk", "outside uk", "from outside"])
            and "cost if joining your partner, parent or child" in normalized_context
        )
        if is_family_partner_fee:
            return (
                "Grounding hint: The user is asking about joining a spouse/partner from outside the UK. "
                "Use the fee row 'Cost if joining your partner, parent or child' and the 'Apply outside the UK' "
                "column. Do not use the adult-dependent-relative fee row."
            )

        return ""


@lru_cache()
def get_rag_service() -> RAGService:
    return RAGService()
