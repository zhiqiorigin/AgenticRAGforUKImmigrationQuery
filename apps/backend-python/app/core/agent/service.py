"""API-facing compatibility layer for Agentic RAG queries."""

from sqlalchemy.orm import Session

from app.core.agent.orchestrator import AgentOrchestrator
from app.core.agent.reflection.response_finalizer import NO_EVIDENCE_ANSWER
from app.core.memory.conversation_memory import ConversationMemoryService
from app.schemas.chat import RAGQueryResponse


class AgentService:
    """Loads/persists conversation memory around the Agentic RAG orchestrator."""

    def __init__(
        self,
        conversation_memory_service: ConversationMemoryService | None = None,
        orchestrator: AgentOrchestrator | None = None,
    ):
        self.conversation_memory_service = conversation_memory_service or ConversationMemoryService()
        self.orchestrator = orchestrator or AgentOrchestrator()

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
        response = await self.orchestrator.run(
            db=db,
            memory=memory,
            question=question,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=category,
            known_facts=known_facts,
            prior_intent=prior_intent,
            system_prompt=system_prompt,
        )
        self.conversation_memory_service.persist(db, memory, response)
        return response


def get_agent_service() -> AgentService:
    from app.core.agent_v2.service import get_agent_v2_service

    return get_agent_v2_service()
