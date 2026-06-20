from langgraph.graph import END, START, StateGraph

from app.core.agent_v2.graph.nodes.critic import CriticNode
from app.core.agent_v2.graph.nodes.evidence_answer import EvidenceAnswerNode
from app.core.agent_v2.graph.nodes.query_understanding import QueryUnderstandingNode
from app.core.agent_v2.graph.nodes.final_response import FinalResponseNode
from app.core.agent_v2.graph.nodes.tool_execution import (
    advance_tool_queue,
    assemble_retrieval_bundle,
    build_tool_execution_node,
)
from app.core.agent_v2.graph.nodes.tool_planning import ToolPlanningNode
from app.core.agent_v2.graph.routes import route_after_tool_execution, route_after_understanding, route_critic
from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.runtime.context import AgentV2RuntimeContext
from app.core.llm.service import LLMService, get_llm_service


class AgentV2Graph:
    def __init__(
        self,
        *,
        query_planner: QueryUnderstandingNode,
        evidence_answer_agent: EvidenceAnswerNode,
        critic_agent: CriticNode,
        llm_service: LLMService | None = None,
    ):
        self.query_planner = query_planner
        self.llm_service = llm_service or query_planner.llm_service or get_llm_service()
        self.graph = self._build(
            evidence_answer_agent=evidence_answer_agent,
            critic_agent=critic_agent,
        )

    def _build(self, *, evidence_answer_agent: EvidenceAnswerNode, critic_agent: CriticNode):
        builder = StateGraph(AgentV2GraphState, context_schema=AgentV2RuntimeContext)
        builder.add_node("query_understanding", self.query_planner)
        builder.add_node("tool_planning", ToolPlanningNode(self.llm_service))
        builder.add_node("tool_execution", build_tool_execution_node())
        builder.add_node("advance_tool_queue", advance_tool_queue)
        builder.add_node("assemble_retrieval", assemble_retrieval_bundle)
        builder.add_node("evidence_answer", evidence_answer_agent)
        builder.add_node("critic", critic_agent)
        builder.add_node("prepare_retrieval_retry", self._prepare_retrieval_retry)
        builder.add_node("prepare_answer_revision", self._prepare_answer_revision)
        builder.add_node("final_response", FinalResponseNode())

        builder.add_edge(START, "query_understanding")
        builder.add_conditional_edges(
            "query_understanding",
            route_after_understanding,
            {"assemble": "assemble_retrieval", "plan_tool": "tool_planning"},
        )
        builder.add_edge("tool_planning", "tool_execution")
        builder.add_edge("tool_execution", "advance_tool_queue")
        builder.add_conditional_edges(
            "advance_tool_queue",
            route_after_tool_execution,
            {"plan_tool": "tool_planning", "assemble": "assemble_retrieval"},
        )
        builder.add_edge("assemble_retrieval", "evidence_answer")
        builder.add_edge("evidence_answer", "critic")
        builder.add_conditional_edges(
            "critic",
            route_critic,
            {
                "retry_retrieval": "prepare_retrieval_retry",
                "revise_once": "prepare_answer_revision",
                "finish": "final_response",
            },
        )
        builder.add_edge("prepare_retrieval_retry", "query_understanding")
        builder.add_edge("prepare_answer_revision", "evidence_answer")
        builder.add_edge("final_response", END)
        return builder.compile()

    async def ainvoke(
        self,
        state: AgentV2GraphState,
        *,
        context: AgentV2RuntimeContext,
    ) -> AgentV2GraphState:
        return await self.graph.ainvoke(state, context=context)

    def _prepare_retrieval_retry(self, state: AgentV2GraphState) -> dict:
        return {"retry_count": state.get("retry_count", 0) + 1}

    def _prepare_answer_revision(self, state: AgentV2GraphState) -> dict:
        return {"revision_count": state.get("revision_count", 0) + 1}
