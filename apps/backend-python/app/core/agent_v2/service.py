from __future__ import annotations

from time import perf_counter
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.agent_v2.runtime.context import AgentV2RuntimeContext
from app.core.agent_v2.runtime.tracing import finalize_run_trace, utc_now_iso
from app.core.memory.conversation_memory import ConversationMemoryService
from app.domain.immigration.categories import detect_category
from app.schemas.chat import RAGQueryResponse

if TYPE_CHECKING:
    from app.core.agent_v2.graph.builder import AgentV2Graph
    from app.core.agent_v2.graph.nodes.critic import CriticNode
    from app.core.agent_v2.graph.nodes.evidence_answer import EvidenceAnswerNode
    from app.core.agent_v2.graph.nodes.query_understanding import QueryUnderstandingNode
    from app.core.agent_v2.graph.nodes.simple_retrieval_planning import (
        SimpleRetrievalPlanningNode,
    )


class AgentV2Service:
    """API-facing service for compact 3-agent Agentic RAG."""

    def __init__(
        self,
        *,
        conversation_memory_service: ConversationMemoryService | None = None,
        graph: AgentV2Graph | None = None,
        query_understanding: QueryUnderstandingNode | SimpleRetrievalPlanningNode | None = None,
        evidence_answer: EvidenceAnswerNode | None = None,
        critic: CriticNode | None = None,
    ):
        from app.core.agent_v2.graph.builder import AgentV2Graph
        from app.core.agent_v2.graph.nodes.critic import CriticNode
        from app.core.agent_v2.graph.nodes.evidence_answer import EvidenceAnswerNode
        from app.core.agent_v2.graph.nodes.simple_retrieval_planning import (
            SimpleRetrievalPlanningNode,
        )

        self.conversation_memory_service = conversation_memory_service or ConversationMemoryService()
        self.query_understanding = query_understanding or SimpleRetrievalPlanningNode()
        self.evidence_answer = evidence_answer or EvidenceAnswerNode()
        self.critic = critic or CriticNode(llm_service=self.query_understanding.llm_service)
        self.graph = graph or AgentV2Graph(
            query_planner=self.query_understanding,
            evidence_answer_agent=self.evidence_answer,
            critic_agent=self.critic,
        )

    async def query(
        self,
        db: Session,
        question: str,
        top_k: int,
        knowledge_base_id: str | None = None,
        conversation_id: str | None = None,
        user_id: str | None = None,
        category: str | None = None,
        known_facts: dict | None = None,
        prior_intent: str | None = None,
        system_prompt: str | None = None,
        run_id: str | None = None,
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
        memory_context = self.conversation_memory_service.project_context(
            memory,
            confirmed_case_facts=known_facts,
            include_conversation_memory=use_memory_context,
        )
        trace_id = run_id or str(uuid4())
        run_started_at = utc_now_iso()
        run_started = perf_counter()
        graph_state = await self.graph.ainvoke(
            {
                "question": question,
                "category": route_category,
                "known_facts": route_known_facts,
                "prior_intent": route_prior_intent,
                "system_prompt": system_prompt,
                "asked_missing_facts": memory.asked_missing_facts if use_memory_context else [],
                "asked_missing_fact_keys": memory.asked_missing_fact_keys if use_memory_context else [],
                "conversation_memory": memory_context.to_graph_payload(),
                "messages": [],
                "tool_results": [],
                "retrieval_passes": [],
                "active_pass_id": "initial",
                "retry_count": 0,
                "revision_count": 0,
                "retrieval_retry_count": 0,
                "answer_revision_count": 0,
                "retrieval_phase": "primary",
                "route_retry_count": 0,
                "diagnostic_retry_count": 0,
                "route_history": [],
                "node_traces": [],
            },
            context=AgentV2RuntimeContext(
                db=db,
                top_k=top_k,
                knowledge_base_id=knowledge_base_id,
                user_id=user_id,
                search_tools=self.query_understanding.search_tools,
                rule_tools=self.query_understanding.rule_tools,
            ),
        )
        response = graph_state["response"]
        node_traces = graph_state.get("node_traces", [])
        finalize_run_trace(
            response=response,
            node_traces=node_traces,
            trace_id=trace_id,
            started_at=run_started_at,
            started_perf=run_started,
        )
        self.conversation_memory_service.persist(db, memory, response)
        return response


def get_agent_v2_service():
    """Compatibility facade for callers not yet renamed to Agent Core.

    The legacy ``AgentV2Service`` class remains importable for characterization
    tests during migration, but production callers receive the new runtime.
    """

    from app.core.agent_core.service import get_agent_core_service

    return get_agent_core_service()
