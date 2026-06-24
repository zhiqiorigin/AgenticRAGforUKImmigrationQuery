from time import perf_counter
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.agent_v2.agents.critic import CriticAgent
from app.core.agent_v2.agents.evidence_answer import EvidenceAnswerAgent
from app.core.agent_v2.agents.query_retrieval import QueryRetrievalAgent
from app.core.agent_v2.graph.builder import AgentV2Graph
from app.core.agent_v2.runtime.context import AgentV2RuntimeContext
from app.core.agent_v2.runtime.tracing import finalize_run_trace, utc_now_iso
from app.schemas.chat import RAGQueryResponse


class AgentV2Supervisor:
    """Compatibility facade over the canonical agent_v2 LangGraph."""

    def __init__(
        self,
        *,
        query_retrieval_agent: QueryRetrievalAgent | None = None,
        evidence_answer_agent: EvidenceAnswerAgent | None = None,
        critic_agent: CriticAgent | None = None,
    ):
        self.query_retrieval_agent = query_retrieval_agent or QueryRetrievalAgent()
        self.evidence_answer_agent = evidence_answer_agent or EvidenceAnswerAgent()
        self.critic_agent = critic_agent or CriticAgent(llm_service=self.query_retrieval_agent.llm_service)
        self.workflow = AgentV2Graph(
            query_planner=self.query_retrieval_agent,
            evidence_answer_agent=self.evidence_answer_agent,
            critic_agent=self.critic_agent,
        )

    async def run(
        self,
        *,
        db: Session,
        question: str,
        top_k: int,
        knowledge_base_id: str | None,
        category: str | None = None,
        known_facts: dict | None = None,
        prior_intent: str | None = None,
        asked_missing_facts: list[str] | None = None,
        asked_missing_fact_keys: list[str] | None = None,
        system_prompt: str | None = None,
    ) -> RAGQueryResponse:
        context = AgentV2RuntimeContext(
            db=db,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            search_tools=self.query_retrieval_agent.search_tools,
            rule_tools=self.query_retrieval_agent.rule_tools,
        )
        trace_id = str(uuid4())
        run_started_at = utc_now_iso()
        run_started = perf_counter()
        state = await self.workflow.ainvoke(
            {
                "question": question,
                "category": category,
                "known_facts": known_facts or {},
                "prior_intent": prior_intent,
                "system_prompt": system_prompt,
                "asked_missing_facts": asked_missing_facts or [],
                "asked_missing_fact_keys": asked_missing_fact_keys or [],
                "messages": [],
                "tool_results": [],
                "retrieval_passes": [],
                "active_pass_id": "initial",
                "retry_count": 0,
                "revision_count": 0,
                "retrieval_retry_count": 0,
                "answer_revision_count": 0,
                "node_traces": [],
            },
            context=context,
        )
        response = state["response"]
        node_traces = state.get("node_traces", [])
        finalize_run_trace(
            response=response,
            node_traces=node_traces,
            trace_id=trace_id,
            started_at=run_started_at,
            started_perf=run_started,
        )
        return response
