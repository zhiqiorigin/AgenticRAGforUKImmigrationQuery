from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.agent_v2.supervisor import AgentV2Supervisor
from app.core.memory.conversation_memory import ConversationMemoryService
from app.domain.immigration.categories import detect_category
from app.schemas.chat import RAGQueryResponse


class AgentV2Service:
    """API-facing service for compact 3-agent Agentic RAG."""

    def __init__(
        self,
        *,
        conversation_memory_service: ConversationMemoryService | None = None,
        supervisor: AgentV2Supervisor | None = None,
    ):
        self.conversation_memory_service = conversation_memory_service or ConversationMemoryService()
        self.supervisor = supervisor or AgentV2Supervisor()

    async def query(
        self,
        db: Session,
        question: str,
        top_k: int,
        knowledge_base_id: str | None = None,
        conversation_id: str | None = None,
        category: str | None = None,
        known_facts: dict | None = None,
        prior_intent: str | None = None,
        system_prompt: str | None = None,
    ) -> RAGQueryResponse:
        memory = self.conversation_memory_service.load(db, conversation_id)
        current_category = category or detect_category(question)
        route_category = current_category or memory.category
        use_memory_context = bool(memory.category and route_category == memory.category)
        route_known_facts = {
            **(memory.known_facts if use_memory_context else {}),
            **(known_facts or {}),
        }
        route_prior_intent = prior_intent or (memory.prior_intent if use_memory_context else None)
        response = await self.supervisor.run(
            db=db,
            question=question,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=route_category,
            known_facts=route_known_facts,
            prior_intent=route_prior_intent,
            asked_missing_facts=memory.asked_missing_facts if use_memory_context else [],
            asked_missing_fact_keys=memory.asked_missing_fact_keys if use_memory_context else [],
            system_prompt=system_prompt,
        )
        self.conversation_memory_service.persist(db, memory, response)
        return response


def get_agent_v2_service() -> AgentV2Service:
    return AgentV2Service()
