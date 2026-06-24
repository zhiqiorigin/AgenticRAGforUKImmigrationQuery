import pytest
from langchain_core.messages import AIMessage, ToolMessage

from app.core.agent_v2.agents.evidence_answer import EvidenceAnswerAgent
from app.core.agent_v2.agents.query_retrieval import QueryRetrievalAgent
from app.core.agent_v2.supervisor import AgentV2Supervisor
from app.core.agent_v2.runtime.context import AgentV2RuntimeContext
from app.core.agent_v2.tools.search_tools import AgentV2SearchTools
from app.core.retrieval.service import RetrievalResult, RetrievalSearchResponse
from app.core.rag.route_hints import RAGRouteHint
from app.schemas.citation import Citation


@pytest.fixture
def anyio_backend():
    return "asyncio"


def result(
    *,
    chunk_id: str = "chunk-1",
    title: str = "Student visa",
    category: str = "student-visas",
    content: str = "You must provide a current passport and a Confirmation of Acceptance for Studies.",
    score: float = 0.9,
) -> RetrievalResult:
    return RetrievalResult(
        chunk_id=chunk_id,
        document_id="doc-1",
        title=title,
        url="https://www.gov.uk/student-visa",
        category=category,
        topic_name=category,
        topic_slug=category,
        category_path=[category],
        section_path=["Documents you must provide"],
        section_title="Documents you must provide",
        content=content,
        score=score,
    )


class FakeRetrievalService:
    def __init__(self, results=None):
        self.results = results if results is not None else [result()]
        self.calls = []

    async def search(self, **kwargs):
        self.calls.append(kwargs)
        return self.results


class FakeTracedRetrievalService:
    async def search_with_trace(self, **kwargs):
        item = result()
        return RetrievalSearchResponse(
            results=[item],
            trace={
                "namespace": kwargs["namespace"],
                "vector_candidates": [{"chunk_id": item.chunk_id, "content": item.content}],
                "bm25_candidates": [],
                "reranked_candidates": [{"chunk_id": item.chunk_id, "status": "selected"}],
                "selected_candidate_ids": [item.chunk_id],
            },
        )


class FakeLLMService:
    async def generate(self, **kwargs):
        return "You must provide a current passport and a Confirmation of Acceptance for Studies."

    async def ainvoke(self, messages, *, tools=None, tool_choice=None):
        if not tools:
            return AIMessage(
                content="You must provide a current passport and a Confirmation of Acceptance for Studies.",
                usage_metadata={"input_tokens": 20, "output_tokens": 10, "total_tokens": 30},
            )
        return AIMessage(
            content="",
            usage_metadata={"input_tokens": 8, "output_tokens": 2, "total_tokens": 10},
            tool_calls=[
                {
                    "name": str(tool_choice),
                    "args": {},
                    "id": f"call-{tool_choice}",
                    "type": "tool_call",
                }
            ],
        )


class CapturingLLMService:
    def __init__(self):
        self.prompt = ""
        self.system_prompt = ""

    async def generate(self, **kwargs):
        self.prompt = kwargs["prompt"]
        return "Grounded answer."

    async def ainvoke(self, messages, *, tools=None, tool_choice=None):
        self.system_prompt = str(messages[0].content)
        self.prompt = str(messages[-1].content)
        return AIMessage(
            content="Grounded answer.",
            usage_metadata={"input_tokens": 12, "output_tokens": 3, "total_tokens": 15},
        )


class EmptyThenCitedSearchTools(AgentV2SearchTools):
    def __init__(self):
        super().__init__(retrieval_service=FakeRetrievalService([]))
        self.calls = 0

    async def hybrid_search(self, **kwargs):
        self.calls += 1
        return [], [], self._trace("hybrid_search", kwargs, 0)

    async def section_lookup(self, **kwargs):
        self.calls += 1
        item = result()
        citation = Citation(
            source_id=item.chunk_id,
            title=item.title,
            url=item.url,
            category=item.category,
            topic_name=item.topic_name,
            topic_slug=item.topic_slug,
            category_path=item.category_path,
            section_path=item.section_path,
            section_title=item.section_title,
            snippet=item.content,
            score=item.score,
        )
        trace = self._trace("section_lookup", kwargs, 1)
        return [item], [citation], trace

    async def bm25_search(self, **kwargs):
        return [], [], self._trace("bm25_search", kwargs, 0)

    def _trace(self, tool, kwargs, count):
        from app.core.agent_v2.contracts import ToolCallTrace

        return ToolCallTrace(
            tool=tool,
            query=kwargs.get("query"),
            namespace=kwargs.get("namespace"),
            result_count=count,
            metadata={"section": kwargs.get("section")} if tool == "section_lookup" else {},
        )


async def test_agent_v2_clarifies_missing_fee_facts(anyio_backend):
    supervisor = AgentV2Supervisor(
        query_retrieval_agent=QueryRetrievalAgent(
            search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService([])),
            llm_service=FakeLLMService(),
        ),
        evidence_answer_agent=EvidenceAnswerAgent(llm_service=FakeLLMService()),
    )

    response = await supervisor.run(
        db=None,
        question="How much does a family visa cost?",
        top_k=5,
        knowledge_base_id=None,
    )

    assert response.agent_state.mode == "agentic_v2"
    assert response.agent_state.selected_tool == "clarification"
    assert response.agent_state.needs_clarification is True
    assert response.agent_state.query_plan["requires_clarification"] is True
    assert response.agent_state.run_trace["duration_ms"] >= 0
    assert {trace["node"] for trace in response.agent_state.node_traces} == {
        "query_understanding",
        "evidence_review",
    }
    assert response.agent_state.run_trace["tool_call_count"] == 0
    assert response.agent_state.run_trace["global_fallback_count"] == 0


async def test_agent_v2_uses_fee_rule_when_facts_match(anyio_backend):
    supervisor = AgentV2Supervisor(
        query_retrieval_agent=QueryRetrievalAgent(llm_service=FakeLLMService()),
        evidence_answer_agent=EvidenceAnswerAgent(llm_service=FakeLLMService()),
    )

    response = await supervisor.run(
        db=None,
        question="How much is a family visa for my spouse applying from outside the UK?",
        top_k=5,
        knowledge_base_id=None,
    )

    assert response.agent_state.mode == "agentic_v2"
    assert response.agent_state.selected_tool == "fee_rule"
    assert response.agent_state.matched_rule_id
    assert response.citations
    assert response.agent_state.critic_verdict == "approve"


async def test_agent_v2_retries_retrieval_once_when_initial_evidence_missing(anyio_backend):
    search_tools = EmptyThenCitedSearchTools()
    supervisor = AgentV2Supervisor(
        query_retrieval_agent=QueryRetrievalAgent(search_tools=search_tools, llm_service=FakeLLMService()),
        evidence_answer_agent=EvidenceAnswerAgent(llm_service=FakeLLMService()),
    )

    response = await supervisor.run(
        db=None,
        question="What documents do I need for a Student visa with a CAS?",
        top_k=5,
        knowledge_base_id=None,
    )

    assert response.agent_state.mode == "agentic_v2"
    assert response.agent_state.retry_count == 1
    assert response.agent_state.selected_tool == "vector_retrieval"
    assert response.citations
    assert response.agent_state.critic_verdict == "approve"
    assert response.agent_state.token_usage == {
        "input_tokens": 28,
        "output_tokens": 12,
        "total_tokens": 40,
    }
    assert [call["tool"] for call in response.agent_state.tool_calls] == [
        "route_search",
        "section_lookup",
    ]
    assert response.agent_state.tool_calls[-1]["namespace"] == "student-visas"
    assert response.agent_state.tool_calls[-1]["metadata"]["section"] == "documents"
    assert [call["pass_id"] for call in response.agent_state.tool_calls] == ["initial", "retry-1"]
    assert response.agent_state.run_trace["tool_call_count"] == 2
    assert response.agent_state.run_trace["global_fallback_count"] == 0
    assert response.agent_state.run_trace["duplicate_chunk_count"] == 0
    retrieved_candidates = [
        candidate
        for retrieval in response.agent_state.retrieval_trace
        for candidate in retrieval["candidates"]
    ]
    assert retrieved_candidates[0]["content"].startswith("You must provide a current passport")
    assert retrieved_candidates[0]["evidence_status"] == "accepted"
    assert response.agent_state.tool_calls[-1]["tool_call_id"]


async def test_agent_v2_no_evidence_stops_before_answer_agent(anyio_backend):
    supervisor = AgentV2Supervisor(
        query_retrieval_agent=QueryRetrievalAgent(
            search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService([])),
            llm_service=FakeLLMService(),
        ),
        evidence_answer_agent=EvidenceAnswerAgent(llm_service=FakeLLMService()),
    )

    response = await supervisor.run(
        db=None,
        question="What documents do I need for a Student visa with a CAS?",
        top_k=5,
        knowledge_base_id=None,
    )

    nodes = [trace["node"] for trace in response.agent_state.node_traces]
    assert response.agent_state.critic_verdict == "not_run"
    assert response.agent_state.evidence_gate_verdict == "no_evidence"
    assert response.agent_state.termination_reason == "evidence_gate:no_evidence"
    assert response.agent_state.retry_count == 1
    assert "evidence_answer" not in nodes
    assert "critic" not in nodes
    assert nodes.count("evidence_review") == 2


def test_retrieval_bundle_uses_only_active_pass_results():
    from types import SimpleNamespace

    from app.core.agent_v2.graph.nodes.tool_execution import assemble_retrieval_bundle
    from app.core.agent_v2.tools.schemas import ToolExecutionResult

    old = result(chunk_id="old", content="Wrong route evidence.")
    current = result(chunk_id="current", content="Current route evidence.")
    query_agent = QueryRetrievalAgent(
        search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService([]))
    )
    query_plan, retrieval_plan, _ = query_agent.plan(
        question="What documents do I need for a Student visa with a CAS?"
    )
    state = {
        "question": "What documents do I need for a Student visa with a CAS?",
        "query_plan": query_plan,
        "retrieval_plan": retrieval_plan,
        "active_pass_id": "retry-1",
        "tool_results": [
            ToolExecutionResult(candidates=[old], pass_id="initial"),
            ToolExecutionResult(candidates=[current], pass_id="retry-1"),
        ],
    }
    runtime = SimpleNamespace(context=SimpleNamespace(search_tools=query_agent.search_tools))

    update = assemble_retrieval_bundle(state, runtime)

    assert [item.chunk_id for item in update["bundle"].candidates] == ["current"]
    assert update["retrieval_passes"][0].pass_id == "retry-1"


async def test_agent_v2_answer_revision_receives_previous_draft(anyio_backend):
    llm_service = CapturingLLMService()
    query_agent = QueryRetrievalAgent(
        search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService([]))
    )
    query_plan = query_agent._build_query_plan(
        question="What documents do I need for a Student visa with a CAS?",
        category=None,
        known_facts=None,
        prior_intent=None,
    )
    retrieval_plan = query_agent._build_retrieval_plan(
        question="What documents do I need for a Student visa with a CAS?",
        query_plan=query_plan,
        retry=False,
    )
    item = result()
    source = Citation(
        source_id=item.chunk_id,
        title=item.title,
        url=item.url,
        category=item.category,
        topic_name=item.topic_name,
        topic_slug=item.topic_slug,
        category_path=item.category_path,
        section_path=item.section_path,
        section_title=item.section_title,
        snippet=item.content,
        score=item.score,
    )
    from app.core.agent_v2.contracts import DraftAnswer, EvidencePack, RetrievalBundle

    bundle = RetrievalBundle(query_plan=query_plan, retrieval_plan=retrieval_plan)
    pack = EvidencePack(
        accepted_citations=[source],
        coverage_by_answer_point={query_plan.answer_points[0].id: [source.source_id]},
        evidence_sufficiency="sufficient",
    )
    previous = DraftAnswer(answer_type="direct", answer="First grounded draft.")

    await EvidenceAnswerAgent(llm_service=llm_service).run(
        question="What documents do I need for a Student visa with a CAS?",
        bundle=bundle,
        evidence_pack=pack,
        previous_draft=previous,
        revision_instruction="Add the missing supported requirement.",
    )

    assert "<previous_draft>" in llm_service.prompt
    assert "First grounded draft." in llm_service.prompt
    assert "Add the missing supported requirement." in llm_service.prompt
    assert "Documents or evidence requested by the user" in llm_service.prompt
    assert source.source_id in llm_service.prompt


async def test_query_retrieval_uses_correlated_langchain_tool_messages(anyio_backend):
    agent = QueryRetrievalAgent(
        search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService()),
        llm_service=FakeLLMService(),
    )

    supervisor = AgentV2Supervisor(
        query_retrieval_agent=agent,
        evidence_answer_agent=EvidenceAnswerAgent(llm_service=FakeLLMService()),
    )
    state = await supervisor.workflow.ainvoke(
        {
            "question": "What documents do I need for a Student visa with a CAS?",
            "known_facts": {},
            "asked_missing_facts": [],
            "asked_missing_fact_keys": [],
            "messages": [],
            "tool_results": [],
            "retry_count": 0,
            "revision_count": 0,
        },
        context=AgentV2RuntimeContext(
            db=None,
            top_k=5,
            knowledge_base_id=None,
            search_tools=agent.search_tools,
            rule_tools=agent.rule_tools,
        ),
    )

    ai_message = next(message for message in state["messages"] if isinstance(message, AIMessage) and message.tool_calls)
    tool_message = next(message for message in state["messages"] if isinstance(message, ToolMessage))

    assert ai_message.tool_calls[0]["name"] == "route_search"
    assert tool_message.tool_call_id == ai_message.tool_calls[0]["id"]
    assert tool_message.name == "route_search"
    assert state["bundle"].tool_calls[0].tool == "route_search"


async def test_agent_v2_hybrid_search_rejects_implicit_global_scope(anyio_backend):
    search_tools = AgentV2SearchTools(retrieval_service=FakeRetrievalService([]))

    with pytest.raises(ValueError, match="requires a validated route namespace"):
        await search_tools.hybrid_search(
            db=None,
            query="visa guidance",
            top_k=5,
            knowledge_base_id=None,
            namespace=None,
        )


async def test_agent_v2_tool_trace_retains_retrieval_pipeline_stages(anyio_backend):
    search_tools = AgentV2SearchTools(retrieval_service=FakeTracedRetrievalService())

    _, _, trace = await search_tools.hybrid_search(
        db=None,
        query="Student visa documents",
        top_k=5,
        knowledge_base_id=None,
        namespace="student-visas",
    )

    pipeline_trace = trace.metadata["retrieval_pipeline"]
    assert pipeline_trace["namespace"] == "student-visas"
    assert pipeline_trace["vector_candidates"][0]["content"].startswith("You must provide")
    assert pipeline_trace["selected_candidate_ids"] == ["chunk-1"]


def test_agent_v2_query_planner_uses_route_hints_for_report_failures():
    agent = QueryRetrievalAgent(search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService([])))

    global_talent = agent._build_query_plan(
        question="Do I need an employer sponsor for a Global Talent visa?",
        category=None,
        known_facts=None,
        prior_intent=None,
    )
    right_to_rent = agent._build_query_plan(
        question="How can I prove my right to rent to a landlord in England?",
        category=None,
        known_facts=None,
        prior_intent=None,
    )
    appeal = agent._build_query_plan(
        question="Can I appeal if my UK visa application was refused?",
        category=None,
        known_facts=None,
        prior_intent=None,
    )

    assert global_talent.category == "work-visas"
    assert global_talent.route == "global-talent"
    assert global_talent.route_namespace is None
    assert global_talent.intent == "eligibility"
    assert right_to_rent.category == "what-you-need-to-do"
    assert right_to_rent.route == "prove-right-to-rent"
    assert right_to_rent.route_namespace is None
    assert right_to_rent.intent == "documents"
    assert appeal.category == "immigration-appeals"
    assert appeal.intent == "eligibility"


@pytest.mark.parametrize(
    ("question", "category"),
    [
        ("What is the Skilled Worker salary threshold?", "work-visas"),
        ("Do I need an employer sponsor for a Global Talent visa?", "work-visas"),
        ("Can I apply for the Graduate Route after my course?", "student-visas"),
        ("What is the family visa minimum income requirement?", "family-visas"),
    ],
)
def test_agent_v2_general_rule_questions_do_not_clarify_when_memory_exists(question, category):
    agent = QueryRetrievalAgent(search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService([])))

    query_plan = agent._build_query_plan(
        question=question,
        category=category,
        known_facts={"conversation_context": True},
        prior_intent="eligibility",
    )

    assert query_plan.facts["asks_general_rule"] is True
    assert query_plan.missing_facts == []
    assert query_plan.requires_clarification is False


def test_agent_v2_retrieval_plan_uses_indexed_category_and_keeps_logical_route():
    agent = QueryRetrievalAgent(search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService([])))
    query_plan = agent._build_query_plan(
        question="Do I need an employer sponsor for a Global Talent visa?",
        category=None,
        known_facts=None,
        prior_intent=None,
    )

    retrieval_plan = agent._build_retrieval_plan(
        question="Do I need an employer sponsor for a Global Talent visa?",
        query_plan=query_plan,
        retry=False,
    )

    assert query_plan.route == "global-talent"
    assert retrieval_plan.primary_namespace == "work-visas"
    assert "Global Talent visa no job offer no employer sponsor eligibility" in retrieval_plan.semantic_queries


def test_agent_v2_retrieval_plan_rejects_unknown_route_namespace():
    class InvalidRouteHintResolver:
        def resolve(self, question):
            return RAGRouteHint(category="work-visas", namespace="invented-route")

    agent = QueryRetrievalAgent(
        search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService([])),
        route_hint_resolver=InvalidRouteHintResolver(),
    )
    query_plan, retrieval_plan, tool_queue = agent.plan(
        question="Can I work in the UK?",
    )

    assert query_plan.route_namespace is None
    assert retrieval_plan.primary_namespace == "work-visas"
    assert tool_queue[0]["args"]["namespace"] == "work-visas"


async def test_high_confidence_route_hint_does_not_call_dynamic_route_model(anyio_backend):
    class ExplodingDynamicPlanner:
        async def plan(self, *, question):
            raise AssertionError("dynamic route planner should not run")

    agent = QueryRetrievalAgent(
        search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService([])),
        llm_service=FakeLLMService(),
    )
    agent.dynamic_route_planner = ExplodingDynamicPlanner()

    update = await agent(
        {
            "question": "Do I need an employer sponsor for a Global Talent visa?",
            "known_facts": {},
            "retry_count": 0,
        }
    )

    assert update["query_plan"].decision_source == "route_hint"
    assert update["query_plan"].route_confidence == "high"
    assert update["query_plan"].route == "global-talent"
    assert update["retrieval_plan"].primary_namespace == "work-visas"


async def test_agent_v2_evidence_answer_applies_final_evidence_budget(anyio_backend):
    llm_service = CapturingLLMService()
    citations = []
    candidates = []
    for index in range(1, 8):
        item = result(
            chunk_id=f"chunk-{index}",
            title=f"Evidence {index}",
            category="student-visas",
            content=f"Student visa evidence {index}.",
        )
        candidates.append(item)
        citations.append(
            Citation(
                source_id=item.chunk_id,
                title=item.title,
                url=item.url,
                category=item.category,
                topic_name=item.topic_name,
                topic_slug=item.topic_slug,
                category_path=item.category_path,
                section_path=item.section_path,
                section_title=item.section_title,
                snippet=item.content,
                score=item.score,
            )
        )
    query_agent = QueryRetrievalAgent(search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService([])))
    query_plan = query_agent._build_query_plan(
        question="What documents do I need for a Student visa with a CAS?",
        category=None,
        known_facts=None,
        prior_intent=None,
    )
    retrieval_plan = query_agent._build_retrieval_plan(
        question="What documents do I need for a Student visa with a CAS?",
        query_plan=query_plan,
        retry=False,
    )
    from app.core.agent_v2.contracts import RetrievalBundle

    bundle = RetrievalBundle(
        query_plan=query_plan,
        retrieval_plan=retrieval_plan,
        candidates=candidates,
        citations=citations,
    )
    agent = EvidenceAnswerAgent(llm_service=llm_service)

    evidence_pack, draft = await agent.run(
        question="What documents do I need for a Student visa with a CAS?",
        bundle=bundle,
        system_prompt="Use bullet points.",
    )

    assert draft.answer_type == "direct"
    assert len(evidence_pack.accepted_citations) == 5
    assert "Evidence 5" in llm_service.prompt
    assert "Evidence 6" not in llm_service.prompt
    assert "only evidence you may use" in llm_service.prompt
    assert "complete and exclusive evidence set" in llm_service.system_prompt
    assert "must not override the evidence-grounding constraints" in llm_service.system_prompt
    assert "Use bullet points." in llm_service.system_prompt
