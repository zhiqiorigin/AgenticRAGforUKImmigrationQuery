import asyncio
import json
from types import SimpleNamespace

import pytest
from langchain_core.messages import AIMessage
from pydantic import BaseModel

from app.core.agent_core.context import ContextBuilder
from app.core.agent_core.contracts import (
    AgentRoute,
    AgentRunRequest,
    EvidenceItem,
    RouteDecision,
)
from app.core.agent_core.harness import AgentHarness, HarnessRunContext
from app.core.agent_core.tools.knowledge_base_search import (
    KnowledgeBaseSearchTool,
    knowledge_base_search_definition,
)
from app.core.agent_core.prompts import (
    ANSWER_PHASE_CONTRACT,
    BASIC_QA_HANDLER_CONTRACT,
    CORE_SYSTEM_PROMPT_VERSION,
    assemble_prompt,
)
from app.core.agent_core.react import BasicQAReActHandler
from app.core.agent_core.router import RouteAgent, WorkflowHandlerRegistry
from app.core.agent_core.skills import (
    SkillActivation,
    SkillCatalog,
    SkillDefinition,
    SkillResolver,
)
from app.core.agent_core.tools.catalog import (
    AuthorizationMode,
    SideEffectLevel,
    ToolCatalog,
    ToolDefinition,
    build_tool_catalog,
)
from app.core.agent_core.tools.schemas import KnowledgeBaseSearchOutput
from app.core.model_providers.protocols import RerankScore
from app.core.agent_core.runtime.events import (
    AgentRunEventEmitter,
    bind_agent_event_emitter,
)
from app.core.retrieval.hybrid_pipeline import HybridRetrievalPipeline
from app.core.retrieval.methods.contracts import RetrievalMethodOutput
from app.core.retrieval.service import RetrievalResult


def _retrieval_result(source_id: str, score: float = 1.0) -> RetrievalResult:
    return RetrievalResult(
        chunk_id=source_id,
        document_id=f"doc-{source_id}",
        title="Student visa",
        url="https://www.gov.uk/student-visa/documents-you-must-provide",
        category="study-visas",
        topic_name="Study visas",
        topic_slug="study-visas",
        category_path=["Visas and immigration"],
        section_path=["Documents"],
        section_title="Documents you must provide",
        content="You must provide a current passport and your CAS.",
        score=score,
    )


class FakeMethod:
    def __init__(self, method: str, results: list[RetrievalResult], state: dict):
        self.method = method
        self.results = results
        self.state = state

    async def retrieve(self, _request):
        self.state["active"] += 1
        self.state["max_active"] = max(self.state["max_active"], self.state["active"])
        await asyncio.sleep(0)
        self.state["active"] -= 1
        return RetrievalMethodOutput(
            method=self.method,
            results=self.results,
            trace={"candidate_count": len(self.results)},
        )


class FakeRerankProvider:
    provider = "fake"
    model_name = "fake-reranker"

    async def rerank(self, *, query, documents):
        return [
            RerankScore(document_id=item.id, score=1.0 if item.id == "sparse" else 0.5)
            for item in documents
        ]


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_hybrid_pipeline_runs_independent_methods_then_rrf_and_rerank():
    state = {"active": 0, "max_active": 0}
    providers = SimpleNamespace(
        embedding=object(),
        rerank=FakeRerankProvider(),
    )
    pipeline = HybridRetrievalPipeline(
        dense=FakeMethod("dense", [_retrieval_result("dense")], state),
        sparse=FakeMethod("sparse", [_retrieval_result("sparse")], state),
        providers=providers,
    )

    result = await pipeline.search(db=object(), query="student visa documents", top_k=2)

    assert state["max_active"] == 2
    assert [item.chunk_id for item in result.results] == ["sparse", "dense"]
    assert result.trace["stages"]["fusion"]["method"] == "rrf"
    assert result.trace["stages"]["neural_rerank"]["degraded"] is False


def test_context_builder_separates_router_and_answer_evidence():
    builder = ContextBuilder()
    envelope = builder.build(request=AgentRunRequest(question="What documents do I need?"))
    envelope.evidence.accepted.append(
        EvidenceItem(
            source_id="source-1",
            document_id="doc-1",
            title="Student visa",
            url="https://www.gov.uk/student-visa",
            content="A passport is required.",
            score=1,
        )
    )

    assert "accepted_evidence" not in builder.project(envelope, phase="router")
    assert builder.project(envelope, phase="answer")["accepted_evidence"][0]["source_id"] == "source-1"


def test_skill_resolver_cannot_expand_handler_tool_allowlist():
    catalog = SkillCatalog(
        [
            SkillDefinition(
                id="fake_skill",
                version="1",
                description="Contract test skill",
                applicable_handlers={"basic_qa_react"},
                activation=SkillActivation.HANDLER,
                instruction_template="Use a specialist checklist.",
                requested_tools={"consequential_tool"},
            )
        ]
    )
    resolver = SkillResolver(catalog)

    with pytest.raises(ValueError, match="cannot expand"):
        resolver.resolve(
            candidate_ids=["fake_skill"],
            handler_id="basic_qa_react",
            handler_tool_allowlist={"knowledge_base_search"},
            available_context_fields=set(),
            token_budget=1000,
        )


def test_router_and_registry_reserve_fixed_workflow_extension():
    workflow_handler = SimpleNamespace(handler_id="application_workflow")
    registry = WorkflowHandlerRegistry()
    registry.register("application", workflow_handler)
    router = RouteAgent(
        workflow_rules=[
            lambda envelope: RouteDecision(
                route=AgentRoute.WORKFLOW,
                handler_id="application_workflow",
                workflow_id="application",
                reason_code="application_task",
            )
            if "application" in envelope.request.question.lower()
            else None
        ]
    )
    envelope = ContextBuilder().build(
        request=AgentRunRequest(question="Help with my visa application")
    )

    decision = router.decide(envelope)

    assert decision.route == AgentRoute.WORKFLOW
    assert registry.get(decision.workflow_id).handler_id == "application_workflow"


class ConsequentialInput(BaseModel):
    value: str


class ConsequentialOutput(BaseModel):
    accepted: bool


@pytest.mark.anyio
async def test_future_consequential_tool_waits_for_auth_and_is_not_deduplicated():
    calls = {"count": 0}

    async def execute(_request, _context):
        calls["count"] += 1
        return ConsequentialOutput(accepted=True)

    catalog = ToolCatalog(
        [
            ToolDefinition(
                name="submit_application",
                version="1",
                description="Submit a confirmed application. Do not call without approval.",
                input_model=ConsequentialInput,
                output_model=ConsequentialOutput,
                error_model=ConsequentialOutput,
                allowed_handlers={"workflow"},
                authorization_mode=AuthorizationMode.USER_CONFIRMATION,
                side_effect_level=SideEffectLevel.CONSEQUENTIAL,
                idempotent=False,
                timeout_seconds=2,
                max_retries=0,
                public_label="Submitting application",
                owner="workflow",
                executor=execute,
            )
        ]
    )
    harness = AgentHarness(catalog)
    context = HarnessRunContext(
        run_id="run-auth",
        handler_id="workflow",
        db=object(),
        top_k=1,
        knowledge_base_id=None,
        category=None,
        user_id="user-1",
    )

    waiting = await harness.execute(
        context=context,
        call_id="call-1",
        tool_name="submit_application",
        arguments={"value": "confirmed payload"},
    )
    assert waiting.status == "authorization_required"
    assert calls["count"] == 0

    context.confirmed_authorizations.add("submit_application")
    await harness.execute(
        context=context,
        call_id="call-2",
        tool_name="submit_application",
        arguments={"value": "confirmed payload"},
    )
    await harness.execute(
        context=context,
        call_id="call-3",
        tool_name="submit_application",
        arguments={"value": "confirmed payload"},
    )
    assert calls["count"] == 2


def test_dynamic_prompt_assembly_keeps_skill_below_core_and_handler_rules():
    prompt = assemble_prompt(
        handler_contract="HANDLER_RULE",
        skill_instructions=["FAKE_SKILL_RULE"],
        phase_contract="PHASE_RULE",
        dynamic_context={"user_data": "untrusted"},
        output_schema="OUTPUT_RULE",
    )
    assembled = f"{prompt.system}\n{prompt.dynamic}"

    assert assembled.index("UKVisaCompass") < assembled.index("HANDLER_RULE")
    assert assembled.index("HANDLER_RULE") < assembled.index("FAKE_SKILL_RULE")
    assert assembled.index("FAKE_SKILL_RULE") < assembled.index("PHASE_RULE")
    dynamic_marker = '"user_data":"untrusted"'
    assert assembled.index("PHASE_RULE") < assembled.index(dynamic_marker)
    assert assembled.index(dynamic_marker) < assembled.index("OUTPUT_RULE")


def test_answer_prompt_requires_the_current_request_language_without_changing_search_language():
    prompt = assemble_prompt(
        handler_contract=BASIC_QA_HANDLER_CONTRACT,
        phase_contract=ANSWER_PHASE_CONTRACT,
        dynamic_context={"current_request": "学生签证需要什么材料？"},
    )

    assert CORE_SYSTEM_PROMPT_VERSION == "agent-core-system.v3"
    assert "Match the primary language of the current user request" in prompt.system
    assert "English evidence does not require an English answer" in prompt.system
    assert "Construct concise English" in prompt.system
    assert "never output planning narration" in prompt.system
    assert "public_reasoning_summary field names" in prompt.system
    assert "function-call syntax" in prompt.system


class FakeChat:
    provider = "fake"
    model_name = "fake-chat"

    def __init__(self):
        self.calls = 0

    async def ainvoke(self, messages, *, tools=None, tool_choice=None):
        self.calls += 1
        if self.calls == 1:
            return AIMessage(
                content=(
                    "I need to search for the answer.\n\n"
                    "public_reasoning_summary: Searching for Student visa documents.\n\n"
                    "knowledge_base_search(query=\"Student visa required documents GOV.UK\")"
                ),
                tool_calls=[
                    {
                        "name": "knowledge_base_search",
                        "args": {
                            "query": "Student visa required documents GOV.UK",
                            "public_reasoning_summary": (
                                "Searching for the current Student visa document requirements."
                            ),
                        },
                        "id": "call-1",
                        "type": "tool_call",
                    }
                ],
            )
        return AIMessage(content="You need a current passport and your CAS.")

    async def generate(self, prompt, system_prompt=None):
        return "You need a current passport and your CAS."

    async def astream_generate(self, prompt, system_prompt=None):
        for delta in ("You need ", "a current passport ", "and your CAS."):
            await asyncio.sleep(0)
            yield delta


class FakeKnowledgeSearch(KnowledgeBaseSearchTool):
    async def __call__(self, request, context):
        return KnowledgeBaseSearchOutput(
            query=request.query,
            evidence=[
                EvidenceItem(
                    source_id="source-1",
                    document_id="doc-1",
                    title="Student visa",
                    url="https://www.gov.uk/student-visa/documents-you-must-provide",
                    section_title="Documents you must provide",
                    content="You must provide a current passport and your CAS.",
                    score=0.95,
                )
            ],
            trace={
                "stages": {
                    "parallel": {
                        "dense": {"candidate_count": 1},
                        "sparse": {"candidate_count": 1},
                    },
                    "fusion": {"candidate_count": 1},
                    "neural_rerank": {"candidate_count": 1, "degraded": False},
                    "selection": {"selected_count": 1},
                }
            },
        )


class RawProtocolAnswerFakeChat(FakeChat):
    def __init__(self):
        super().__init__()
        self.answer_stream_calls = 0

    async def astream_generate(self, prompt, system_prompt=None):
        self.answer_stream_calls += 1
        if self.answer_stream_calls == 1:
            yield (
                '{"tool":"knowledge_base_search","arguments":{"query":"Student visa '
                'required documents GOV.UK"},"public_reasoning_summary":"Searching"}'
            )
            return
        yield "You need a current passport and your CAS."


class PausedAnswerStreamFakeChat(FakeChat):
    def __init__(self):
        super().__init__()
        self.first_delta_produced = asyncio.Event()
        self.release_remaining = asyncio.Event()

    async def astream_generate(self, prompt, system_prompt=None):
        yield "The first grounded part. "
        self.first_delta_produced.set()
        await self.release_remaining.wait()
        yield "The remaining grounded part."


@pytest.mark.anyio
async def test_answer_delta_is_published_before_provider_stream_completes():
    chat = PausedAnswerStreamFakeChat()
    emitter = AgentRunEventEmitter(run_id="run-live-answer")
    handler = BasicQAReActHandler(
        chat=chat,
        harness=AgentHarness(build_tool_catalog([])),
        context_builder=ContextBuilder(),
    )

    task = asyncio.create_task(
        handler._stream_answer(
            prompt="Answer from accepted evidence.",
            system_prompt="Use only accepted evidence.",
            emitter=emitter,
            attachments=[],
        )
    )
    await asyncio.wait_for(chat.first_delta_produced.wait(), timeout=1)

    deltas_before_completion = [
        event.delta for event in emitter.replay() if event.type == "answer_delta"
    ]
    assert deltas_before_completion == ["The first grounded part. "]
    assert task.done() is False

    chat.release_remaining.set()
    answer = await asyncio.wait_for(task, timeout=1)

    assert answer == "The first grounded part. The remaining grounded part."


def test_knowledge_search_tool_schema_does_not_expose_namespace():
    definition = knowledge_base_search_definition(
        FakeKnowledgeSearch.__new__(FakeKnowledgeSearch)
    )

    assert "namespace" not in definition.input_model.model_json_schema()["properties"]


@pytest.mark.anyio
async def test_knowledge_search_ignores_legacy_model_namespace_and_uses_runtime_scope():
    search = FakeKnowledgeSearch.__new__(FakeKnowledgeSearch)
    harness = AgentHarness(
        build_tool_catalog([knowledge_base_search_definition(search)])
    )

    result = await harness.execute(
        context=HarnessRunContext(
            run_id="run-runtime-scope",
            handler_id="basic_qa_react",
            db=object(),
            top_k=5,
            knowledge_base_id=None,
            category="student-visas",
            user_id=None,
        ),
        call_id="call-runtime-scope",
        tool_name="knowledge_base_search",
        arguments={
            "query": "Student visa required documents GOV.UK",
            "namespace": "student-visa",
        },
    )

    assert result.status == "succeeded"
    assert result.error is None


class MultiSearchFakeChat(FakeChat):
    async def ainvoke(self, messages, *, tools=None, tool_choice=None):
        self.calls += 1
        if self.calls <= 2:
            target = "required documents" if self.calls == 1 else "financial evidence"
            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "knowledge_base_search",
                        "args": {
                            "query": f"Student visa {target} GOV.UK",
                            "intent": (
                                "discover"
                                if self.calls == 1
                                else "fill_evidence_gap"
                            ),
                            "public_reasoning_summary": (
                                f"The current evidence still needs direct support for {target}."
                            ),
                        },
                        "id": f"call-{self.calls}",
                        "type": "tool_call",
                    }
                ],
            )
        return AIMessage(content="READY_TO_ANSWER")


@pytest.mark.anyio
async def test_react_loop_searches_observes_then_streams_after_evidence_gate():
    chat = FakeChat()
    search = FakeKnowledgeSearch.__new__(FakeKnowledgeSearch)
    catalog = build_tool_catalog([knowledge_base_search_definition(search)])
    harness = AgentHarness(catalog)
    builder = ContextBuilder()
    envelope = builder.build(
        request=AgentRunRequest(
            question="What documents do I need for a Student visa?",
            category="study-visas",
        )
    )
    route = RouteAgent().decide(envelope)
    handler = BasicQAReActHandler(chat=chat, harness=harness, context_builder=builder)

    emitter = AgentRunEventEmitter(run_id=envelope.run_id)
    with bind_agent_event_emitter(emitter):
        result = await handler.run(
            envelope=envelope,
            route=route,
            runtime=HarnessRunContext(
                run_id=envelope.run_id,
                handler_id=route.handler_id,
                db=object(),
                top_k=5,
                knowledge_base_id=None,
                category="study-visas",
                user_id=None,
            ),
        )

    assert chat.calls == 2
    assert result.cursor.evidence_gate_status == "accepted"
    assert result.working_state.iteration == 2
    assert result.tool_calls[0]["tool"] == "knowledge_base_search"
    assert result.evidence[0].source_id == "source-1"
    answer_events = [
        event for event in emitter.replay() if event.type.startswith("answer.")
        or event.type == "answer_delta"
    ]
    assert [event.type for event in answer_events] == [
        "answer.started",
        "answer_delta",
        "answer_delta",
        "answer_delta",
        "answer.completed",
    ]
    assert "".join(
        event.delta for event in answer_events if event.type == "answer_delta"
    ) == result.answer
    public_event_payload = json.dumps(
        [event.model_dump(by_alias=True, mode="json") for event in emitter.replay()],
        ensure_ascii=False,
    )
    assert "public_reasoning_summary" not in public_event_payload
    assert "knowledge_base_search(" not in public_event_payload
    assert "Student visa required documents GOV.UK" not in public_event_payload


@pytest.mark.anyio
async def test_react_loop_rewrites_agent_protocol_before_publishing_answer_deltas():
    chat = RawProtocolAnswerFakeChat()
    harness = AgentHarness(
        build_tool_catalog([knowledge_base_search_definition(FakeKnowledgeSearch.__new__(FakeKnowledgeSearch))])
    )
    builder = ContextBuilder()
    envelope = builder.build(request=AgentRunRequest(question="What documents do I need?"))
    emitter = AgentRunEventEmitter(run_id=envelope.run_id)

    with bind_agent_event_emitter(emitter):
        result = await BasicQAReActHandler(
            chat=chat,
            harness=harness,
            context_builder=builder,
        ).run(
            envelope=envelope,
            route=RouteAgent().decide(envelope),
            runtime=HarnessRunContext(
                run_id=envelope.run_id,
                handler_id="basic_qa_react",
                db=object(),
                top_k=5,
                knowledge_base_id=None,
                category="study-visas",
                user_id=None,
            ),
        )

    assert chat.answer_stream_calls == 2
    assert result.answer == "You need a current passport and your CAS."
    public_event_payload = json.dumps(
        [event.model_dump(by_alias=True, mode="json") for event in emitter.replay()],
        ensure_ascii=False,
    )
    assert "public_reasoning_summary" not in public_event_payload
    assert '"tool":"knowledge_base_search"' not in public_event_payload


@pytest.mark.anyio
async def test_react_loop_can_target_a_second_evidence_gap_before_streaming():
    chat = MultiSearchFakeChat()
    search = FakeKnowledgeSearch.__new__(FakeKnowledgeSearch)
    harness = AgentHarness(
        build_tool_catalog([knowledge_base_search_definition(search)])
    )
    builder = ContextBuilder()
    envelope = builder.build(
        request=AgentRunRequest(
            question="What documents and financial evidence do I need?",
            category="study-visas",
        )
    )
    route = RouteAgent().decide(envelope)
    emitter = AgentRunEventEmitter(run_id=envelope.run_id)

    with bind_agent_event_emitter(emitter):
        result = await BasicQAReActHandler(
            chat=chat,
            harness=harness,
            context_builder=builder,
        ).run(
            envelope=envelope,
            route=route,
            runtime=HarnessRunContext(
                run_id=envelope.run_id,
                handler_id=route.handler_id,
                db=object(),
                top_k=8,
                knowledge_base_id=None,
                category="study-visas",
                user_id=None,
            ),
        )

    assert chat.calls == 3
    assert len(result.tool_calls) == 2
    public_reasons = [
        event.delta
        for event in emitter.replay()
        if event.type == "thinking.delta"
        and event.summary_kind == "action_reason"
    ]
    assert "required documents" in "".join(public_reasons)
    assert "financial evidence" in "".join(public_reasons)
