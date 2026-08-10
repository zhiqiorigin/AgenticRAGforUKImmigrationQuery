import pytest

from app.core.agent_core.contracts import AgentRoute, AgentRunRequest, RouteDecision
from app.core.agent_core.context import ContextBuilder
from app.core.agent_core.general_qa import GeneralQAHandler
from app.core.agent_core.graph import AgentCoreGraph
from app.core.agent_core.harness import AgentHarness, HarnessRunContext
from app.core.agent_core.router import WorkflowHandlerRegistry
from app.core.agent_core.tools.catalog import (
    AuthorizationMode,
    SideEffectLevel,
    ToolCatalog,
    ToolDefinition,
)
from app.core.agent_core.tools.schemas import ToolError
from pydantic import BaseModel


class EmptyInput(BaseModel):
    pass


class EmptyOutput(BaseModel):
    ok: bool = True


class FakeChat:
    provider = "test"
    model_name = "test"

    async def generate(self, prompt, system_prompt=None):
        assert "application" not in prompt.lower()
        return "A general answer."


class RecordingHandler:
    handler_id = "basic_qa_react"

    async def run(self, **_kwargs):
        raise AssertionError("Policy handler must not run for general QA")


class RecordingApplicationHandler:
    handler_id = "application_assistant"

    async def run(self, **_kwargs):
        raise AssertionError("Application handler must not run for general QA")


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_graph_isolates_general_qa_from_application_context_and_tools():
    graph = AgentCoreGraph(
        route_agent=object(),
        basic_qa=RecordingHandler(),
        application_assistant=RecordingApplicationHandler(),
        workflows=WorkflowHandlerRegistry(),
        general_qa=GeneralQAHandler(FakeChat()),
    )
    route = RouteDecision(
        route=AgentRoute.BASIC_QA,
        handler_id="general_qa",
        workflow_id="general_qa",
        reason_code="general_question",
    )
    runtime = HarnessRunContext(
        run_id="general-run",
        handler_id="unrouted",
        db=object(),
        top_k=1,
        knowledge_base_id=None,
        category=None,
        user_id="user-1",
        application_context={"snapshotsByCaseRef": {"secret": {}}},
    )
    state = await graph.ainvoke(
        envelope=ContextBuilder().build(request=AgentRunRequest(question="Translate hello")),
        runtime=runtime,
        route=route,
    )

    assert state["result"].answer == "A general answer."
    assert runtime.allowed_tools == frozenset()
    assert runtime.runtime_scopes == set()


@pytest.mark.anyio
async def test_harness_rejects_tool_outside_workflow_capability():
    async def execute(_input, _context):
        return EmptyOutput()

    harness = AgentHarness(
        ToolCatalog(
            [
                ToolDefinition(
                    name="test_tool",
                    version="1",
                    description="Test only.",
                    input_model=EmptyInput,
                    output_model=EmptyOutput,
                    error_model=ToolError,
                    allowed_handlers={"general_qa"},
                    authorization_mode=AuthorizationMode.NONE,
                    side_effect_level=SideEffectLevel.READ_ONLY,
                    idempotent=True,
                    timeout_seconds=1,
                    max_retries=0,
                    public_label="Test",
                    owner="test",
                    executor=execute,
                )
            ]
        )
    )
    result = await harness.execute(
        context=HarnessRunContext(
            run_id="general-run",
            handler_id="general_qa",
            db=object(),
            top_k=1,
            knowledge_base_id=None,
            category=None,
            user_id="user-1",
            allowed_tools=frozenset(),
        ),
        call_id="call-1",
        tool_name="test_tool",
        arguments={},
    )

    assert result.error["code"] == "workflow_tool_not_allowed"
