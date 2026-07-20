from langgraph.graph import END, START, StateGraph

from app.core.agent_v2.graph.nodes.critic import CriticNode
from app.core.agent_v2.graph.nodes.evidence_answer import EvidenceAnswerNode
from app.core.agent_v2.graph.nodes.evidence_review import EvidenceReviewNode
from app.core.agent_v2.graph.nodes.query_understanding import QueryUnderstandingNode
from app.core.agent_v2.graph.nodes.simple_retrieval_planning import SimpleRetrievalPlanningNode
from app.core.agent_v2.graph.nodes.scope_decision import ScopeDecisionNode, ScopeResponseNode
from app.core.agent_v2.graph.nodes.final_response import FinalResponseNode
from app.core.agent_v2.graph.nodes.retrieval_reflection import (
    RetrievalReflectionNode,
    corrective_failure_response,
    prepare_corrective_retrieval_retry,
    prepare_global_diagnostic,
    prepare_route_retry,
)
from app.core.agent_v2.agents import RetrievalReflectionAgent
from app.core.agent_v2.graph.nodes.tool_execution import (
    advance_tool_queue,
    assemble_retrieval_bundle,
    build_tool_execution_node,
)
from app.core.agent_v2.graph.nodes.tool_dispatch import ToolDispatchNode
from app.core.agent_v2.graph.routes import (
    route_after_evidence_review,
    route_after_assembly,
    route_after_retrieval_reflection,
    route_after_scope_decision,
    route_after_tool_execution,
    route_after_understanding,
    route_critic,
)
from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.runtime.context import AgentV2RuntimeContext


class AgentV2Graph:
    def __init__(
        self,
        *,
        query_planner: QueryUnderstandingNode | SimpleRetrievalPlanningNode,
        evidence_answer_agent: EvidenceAnswerNode,
        critic_agent: CriticNode,
    ):
        self.query_planner = query_planner
        self.graph = self._build(
            evidence_answer_agent=evidence_answer_agent,
            critic_agent=critic_agent,
        )

    def _build(self, *, evidence_answer_agent: EvidenceAnswerNode, critic_agent: CriticNode):
        builder = StateGraph(AgentV2GraphState, context_schema=AgentV2RuntimeContext)
        builder.add_node("scope_decision", ScopeDecisionNode())
        builder.add_node("scope_response", ScopeResponseNode())
        builder.add_node("query_understanding", self.query_planner)
        builder.add_node("tool_dispatch", ToolDispatchNode())
        builder.add_node("tool_execution", build_tool_execution_node())
        builder.add_node("advance_tool_queue", advance_tool_queue)
        builder.add_node("assemble_retrieval", assemble_retrieval_bundle)
        builder.add_node("evidence_review", EvidenceReviewNode())
        builder.add_node(
            "retrieval_reflection",
            RetrievalReflectionNode(
                agent=RetrievalReflectionAgent(llm_service=critic_agent.llm_service)
            ),
        )
        builder.add_node("evidence_answer", evidence_answer_agent)
        builder.add_node("critic", critic_agent)
        builder.add_node("prepare_global_diagnostic", prepare_global_diagnostic)
        builder.add_node("prepare_route_retry", prepare_route_retry)
        builder.add_node("prepare_corrective_retrieval_retry", prepare_corrective_retrieval_retry)
        builder.add_node("corrective_failure_response", corrective_failure_response)
        builder.add_node("prepare_answer_revision", self._prepare_answer_revision)
        builder.add_node("final_response", FinalResponseNode())

        builder.add_edge(START, "scope_decision")
        builder.add_conditional_edges(
            "scope_decision",
            route_after_scope_decision,
            {"continue": "query_understanding", "stop": "scope_response"},
        )
        builder.add_edge("scope_response", "final_response")
        builder.add_conditional_edges(
            "query_understanding",
            route_after_understanding,
            {"assemble": "assemble_retrieval", "plan_tool": "tool_dispatch"},
        )
        builder.add_edge("tool_dispatch", "tool_execution")
        builder.add_edge("tool_execution", "advance_tool_queue")
        builder.add_conditional_edges(
            "advance_tool_queue",
            route_after_tool_execution,
            {"plan_tool": "tool_dispatch", "assemble": "assemble_retrieval"},
        )
        builder.add_conditional_edges(
            "assemble_retrieval",
            route_after_assembly,
            {"review": "evidence_review", "reflect": "retrieval_reflection"},
        )
        builder.add_conditional_edges(
            "evidence_review",
            route_after_evidence_review,
            {
                "answer": "evidence_answer",
                "diagnose": "prepare_global_diagnostic",
                "corrective_finish": "corrective_failure_response",
                "finish": "final_response",
            },
        )
        builder.add_edge("prepare_global_diagnostic", "tool_dispatch")
        builder.add_conditional_edges(
            "retrieval_reflection",
            route_after_retrieval_reflection,
            {
                "reroute": "prepare_route_retry",
                "retry_retrieval": "prepare_corrective_retrieval_retry",
                "finish": "corrective_failure_response",
            },
        )
        builder.add_edge("prepare_route_retry", "query_understanding")
        builder.add_edge("prepare_corrective_retrieval_retry", "tool_dispatch")
        builder.add_edge("corrective_failure_response", "final_response")
        builder.add_edge("evidence_answer", "critic")
        builder.add_conditional_edges(
            "critic",
            route_critic,
            {
                "revise": "prepare_answer_revision",
                "finish": "final_response",
            },
        )
        builder.add_edge("prepare_answer_revision", "evidence_answer")
        builder.add_edge("final_response", END)
        return builder.compile()

    async def ainvoke(
        self,
        state: AgentV2GraphState,
        *,
        context: AgentV2RuntimeContext,
    ) -> AgentV2GraphState:
        # A failed scoped pass can add one diagnostic pass and one bounded
        # corrective pass; each queued tool consumes several graph steps.
        return await self.graph.ainvoke(state, context=context, config={"recursion_limit": 50})

    def _prepare_retrieval_retry(self, state: AgentV2GraphState) -> dict:
        count = state.get("retrieval_retry_count", 0) + 1
        return {
            "retrieval_retry_count": count,
            "retry_count": count,
            "active_pass_id": f"retry-{count}",
        }

    def _prepare_answer_revision(self, state: AgentV2GraphState) -> dict:
        count = state.get("answer_revision_count", 0) + 1
        return {
            "previous_draft": state["draft"],
            "answer_revision_count": count,
            "revision_count": count,
        }
