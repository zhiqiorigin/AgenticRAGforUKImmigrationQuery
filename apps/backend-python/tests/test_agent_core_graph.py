import pytest

from app.core.agent_core.context import ContextBuilder
from app.core.agent_core.contracts import AgentRoute, AgentRunRequest, RouteDecision
from app.core.agent_core.graph import AgentCoreGraph
from app.core.agent_core.harness import HarnessRunContext
from app.core.agent_core.router import WorkflowHandlerRegistry


@pytest.fixture
def anyio_backend():
    return "asyncio"


class UnusedRouter:
    def decide(self, _envelope):
        raise AssertionError("A precomputed route must not be decided twice")


class FixedRouter:
    def __init__(self, route):
        self.route = route
        self.calls = 0

    def decide(self, _envelope):
        self.calls += 1
        return self.route


class RecordingHandler:
    def __init__(self, handler_id: str, result: str):
        self.handler_id = handler_id
        self.result = result
        self.calls = []

    async def run(self, *, envelope, route, runtime):
        self.calls.append((envelope, route, runtime))
        return self.result


def _runtime(handler_id: str) -> HarnessRunContext:
    return HarnessRunContext(
        run_id="graph-run",
        handler_id=handler_id,
        db=object(),
        top_k=5,
        knowledge_base_id=None,
        category=None,
        user_id=None,
    )


@pytest.mark.anyio
async def test_graph_runs_policy_react_for_precomputed_basic_route():
    basic = RecordingHandler("basic_qa_react", "policy-result")
    application = RecordingHandler("application_assistant", "application-result")
    graph = AgentCoreGraph(
        route_agent=UnusedRouter(),
        basic_qa=basic,
        application_assistant=application,
        workflows=WorkflowHandlerRegistry(),
    )
    envelope = ContextBuilder().build(request=AgentRunRequest(question="Student visa documents"))
    route = RouteDecision(
        route=AgentRoute.BASIC_QA,
        handler_id="basic_qa_react",
        reason_code="policy",
    )

    state = await graph.ainvoke(envelope=envelope, runtime=_runtime(route.handler_id), route=route)

    assert state["route"] == route
    assert state["result"] == "policy-result"
    assert len(basic.calls) == 1
    assert application.calls == []


@pytest.mark.anyio
async def test_graph_runs_application_workflow_for_application_route():
    basic = RecordingHandler("basic_qa_react", "policy-result")
    application = RecordingHandler("application_assistant", "application-result")
    graph = AgentCoreGraph(
        route_agent=UnusedRouter(),
        basic_qa=basic,
        application_assistant=application,
        workflows=WorkflowHandlerRegistry(),
    )
    envelope = ContextBuilder().build(request=AgentRunRequest(question="Review my application"))
    route = RouteDecision(
        route=AgentRoute.WORKFLOW,
        handler_id="application_assistant",
        workflow_id="application",
        reason_code="application",
    )

    state = await graph.ainvoke(envelope=envelope, runtime=_runtime(route.handler_id), route=route)

    assert state["result"] == "application-result"
    assert len(application.calls) == 1
    assert basic.calls == []


@pytest.mark.anyio
async def test_graph_owns_route_decision_and_sets_application_runtime_scope():
    route = RouteDecision(
        route=AgentRoute.WORKFLOW,
        handler_id="application_assistant",
        workflow_id="application",
        reason_code="application",
    )
    router = FixedRouter(route)
    basic = RecordingHandler("basic_qa_react", "policy-result")
    application = RecordingHandler("application_assistant", "application-result")
    graph = AgentCoreGraph(
        route_agent=router,
        basic_qa=basic,
        application_assistant=application,
        workflows=WorkflowHandlerRegistry(),
    )
    runtime = _runtime("unrouted")
    envelope = ContextBuilder().build(request=AgentRunRequest(question="Review my application"))

    state = await graph.ainvoke(envelope=envelope, runtime=runtime)

    assert router.calls == 1
    assert state["route"] == route
    assert runtime.handler_id == "application_assistant"
    assert "tool:application_context_read" in runtime.runtime_scopes
