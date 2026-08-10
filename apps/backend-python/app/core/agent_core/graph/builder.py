from __future__ import annotations

import asyncio
from contextvars import ContextVar
from typing import TYPE_CHECKING

from langgraph.graph import END, START, StateGraph

from app.core.agent_core.graph.state import AgentCoreGraphState


_run_runtime: ContextVar["HarnessRunContext | None"] = ContextVar(
    "agent_core_graph_runtime", default=None
)

if TYPE_CHECKING:
    from app.core.agent_core.application_assistant import ApplicationAssistantHandler
    from app.core.agent_core.general_qa import GeneralQAHandler
    from app.core.agent_core.react import BasicQAReActHandler
    from app.core.agent_core.router import RouteAgent, WorkflowHandlerRegistry
    from app.core.agent_core.context import ContextEnvelopeV1
    from app.core.agent_core.harness import HarnessRunContext
    from app.core.agent_core.workflows import WorkflowCapability


class AgentCoreGraph:
    """Production graph shell around bounded policy and application workflows.

    The initial migration makes the public route decision and workflow
    selection explicit in LangGraph while preserving the existing handlers'
    tested ReAct/tool behaviour.  Subsequent migrations can split either
    handler into finer graph nodes without changing the API facade.
    """

    def __init__(
        self,
        *,
        route_agent: RouteAgent,
        basic_qa: BasicQAReActHandler,
        application_assistant: ApplicationAssistantHandler,
        workflows: WorkflowHandlerRegistry,
        general_qa: GeneralQAHandler | None = None,
    ):
        self._route_agent = route_agent
        self._basic_qa = basic_qa
        self._application_assistant = application_assistant
        self._general_qa = general_qa
        self._workflows = workflows
        self._checkpointer = None
        self._graph = self._build()

    def _build(self):
        builder = StateGraph(AgentCoreGraphState)
        builder.add_node("route_domain", self._route_domain)
        builder.add_node("policy_react", self._run_policy_react)
        builder.add_node("application_workflow", self._run_application_workflow)
        builder.add_node("general_qa", self._run_general_qa)

        builder.add_edge(START, "route_domain")
        builder.add_conditional_edges(
            "route_domain",
            self._route_after_domain,
            {
                "policy": "policy_react",
                "application": "application_workflow",
                "general_qa": "general_qa",
            },
        )
        builder.add_edge("policy_react", END)
        builder.add_edge("application_workflow", END)
        builder.add_edge("general_qa", END)
        return builder.compile(checkpointer=self._checkpointer)

    def configure_checkpointer(self, checkpointer) -> None:
        """Recompile with an official durable LangGraph checkpointer."""

        self._checkpointer = checkpointer
        self._graph = self._build()

    async def ainvoke(
        self,
        *,
        envelope: ContextEnvelopeV1,
        runtime: HarnessRunContext,
        route=None,
    ) -> AgentCoreGraphState:
        state = {"envelope": envelope}
        if route is not None:
            state["route"] = route
        token = _run_runtime.set(runtime)
        try:
            return await self._graph.ainvoke(
                state,
                config={"configurable": {"thread_id": envelope.run_id}},
            )
        finally:
            _run_runtime.reset(token)

    async def _route_domain(self, state: AgentCoreGraphState) -> dict:
        route = state.get("route")
        if route is None:
            candidate = self._route_agent.decide(state["envelope"])
            route = await candidate if asyncio.iscoroutine(candidate) else candidate
        runtime = self._runtime()
        capability = self._capability_for_route(route)
        runtime.handler_id = capability.handler_id
        runtime.workflow_id = capability.workflow_id
        runtime.allowed_tools = capability.allowed_tools
        runtime.runtime_scopes = {f"tool:{name}" for name in capability.allowed_tools}
        return {"route": route}

    @staticmethod
    def _route_after_domain(state: AgentCoreGraphState) -> str:
        handler_id = state["route"].handler_id
        if handler_id == "basic_qa_react":
            return "policy"
        if handler_id == "general_qa":
            return "general_qa"
        return "application"

    async def _run_policy_react(self, state: AgentCoreGraphState) -> dict:
        result = await self._basic_qa.run(
            envelope=state["envelope"],
            route=state["route"],
            runtime=self._runtime(),
        )
        return {"result": result}

    async def _run_general_qa(self, state: AgentCoreGraphState) -> dict:
        if self._general_qa is None:
            raise RuntimeError("General QA handler is not configured")
        result = await self._general_qa.run(
            envelope=state["envelope"],
            route=state["route"],
            runtime=self._runtime(),
        )
        return {"result": result}

    @staticmethod
    def _capability_for_route(route):
        from app.core.agent_core.workflows import WORKFLOW_CAPABILITIES

        if route.handler_id == "basic_qa_react":
            return WORKFLOW_CAPABILITIES["policy"]
        if route.handler_id == "application_assistant":
            return WORKFLOW_CAPABILITIES["application"]
        if route.handler_id == "general_qa":
            return WORKFLOW_CAPABILITIES["general_qa"]
        raise ValueError(f"Unsupported graph handler: {route.handler_id}")

    async def _run_application_workflow(self, state: AgentCoreGraphState) -> dict:
        route = state["route"]
        handler = (
            self._application_assistant
            if route.handler_id == self._application_assistant.handler_id
            else self._workflows.get(route.workflow_id or route.handler_id)
        )
        result = await handler.run(
            envelope=state["envelope"],
            route=route,
            runtime=self._runtime(),
        )
        return {"result": result}

    @staticmethod
    def _runtime():
        runtime = _run_runtime.get()
        if runtime is None:
            raise RuntimeError("Graph runtime dependencies are unavailable")
        return runtime
