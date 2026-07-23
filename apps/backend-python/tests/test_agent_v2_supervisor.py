import pytest
from langchain_core.messages import AIMessage, ToolMessage

from app.core.agent_v2.graph.builder import AgentV2Graph
from app.core.agent_v2.context import EvidenceAnswerContextBuilder
from app.core.agent_v2.graph.nodes.evidence_answer import EvidenceAnswerNode as EvidenceAnswerAgent
from app.core.agent_v2.graph.nodes.query_understanding import QueryUnderstandingNode as QueryRetrievalAgent
from app.core.agent_v2.runtime.context import AgentV2RuntimeContext
from app.core.agent_v2.runtime.tracing import finalize_run_trace, utc_now_iso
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


class NamespaceAwareRetrievalService:
    def __init__(self):
        self.calls = []

    async def search_with_trace(self, **kwargs):
        self.calls.append(kwargs)
        namespace = kwargs.get("namespace")
        item = result(
            chunk_id="global" if namespace is None else "scoped",
            title="Global result" if namespace is None else "Scoped result",
            score=0.95 if namespace is None else 0.9,
        )
        item.url = "https://www.gov.uk/global-result" if namespace is None else "https://www.gov.uk/scoped-result"
        item.section_title = "Global evidence" if namespace is None else "Scoped evidence"
        return RetrievalSearchResponse(
            results=[item],
            trace={
                "query": kwargs["query"],
                "namespace": namespace,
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
        args = (
            {
                "verdict": "approve",
                "feedback": "",
                "issue_type": "none",
                "failed_claim": "",
                "evidence_ids": [],
                "evidence_relation": "supported",
            }
            if str(tool_choice) == "submit_safety_reflection"
            else {}
        )
        return AIMessage(
            content="",
            usage_metadata={"input_tokens": 8, "output_tokens": 2, "total_tokens": 10},
            tool_calls=[
                {
                    "name": str(tool_choice),
                    "args": args,
                    "id": f"call-{tool_choice}",
                    "type": "tool_call",
                }
            ],
        )


class AgentV2Supervisor:
    """Test-only runner around the canonical AgentV2Graph."""

    def __init__(
        self,
        *,
        query_retrieval_agent=None,
        evidence_answer_agent=None,
        critic_agent=None,
    ):
        from app.core.agent_v2.graph.nodes.critic import CriticNode

        self.query_retrieval_agent = query_retrieval_agent or QueryRetrievalAgent()
        self.evidence_answer_agent = evidence_answer_agent or EvidenceAnswerAgent()
        self.critic_agent = critic_agent or CriticNode(llm_service=self.query_retrieval_agent.llm_service)
        self.workflow = AgentV2Graph(
            query_planner=self.query_retrieval_agent,
            evidence_answer_agent=self.evidence_answer_agent,
            critic_agent=self.critic_agent,
        )

    async def run(
        self,
        *,
        db,
        question,
        top_k,
        knowledge_base_id,
        category=None,
        known_facts=None,
        prior_intent=None,
        asked_missing_facts=None,
        asked_missing_fact_keys=None,
        system_prompt=None,
    ):
        import time
        from uuid import uuid4

        started_at = utc_now_iso()
        started = time.perf_counter()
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
            context=AgentV2RuntimeContext(
                db=db,
                top_k=top_k,
                knowledge_base_id=knowledge_base_id,
                search_tools=self.query_retrieval_agent.search_tools,
                rule_tools=self.query_retrieval_agent.rule_tools,
            ),
        )
        response = state["response"]
        finalize_run_trace(
            response=response,
            node_traces=state.get("node_traces", []),
            trace_id=str(uuid4()),
            started_at=started_at,
            started_perf=started,
        )
        return response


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
        self.call_kwargs = []

    async def hybrid_search(self, **kwargs):
        self.calls += 1
        self.call_kwargs.append(dict(kwargs))
        return [], [], self._trace("hybrid_search", kwargs, 0)

    async def section_lookup(self, **kwargs):
        self.calls += 1
        self.call_kwargs.append(dict(kwargs))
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
        "scope_decision",
    }
    assert response.agent_state.run_trace["tool_call_count"] == 0
    assert response.agent_state.run_trace["global_fallback_count"] == 0


async def test_agent_v2_refuses_unsafe_request_before_retrieval(anyio_backend):
    supervisor = AgentV2Supervisor(
        query_retrieval_agent=QueryRetrievalAgent(
            search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService([])),
            llm_service=FakeLLMService(),
        ),
        evidence_answer_agent=EvidenceAnswerAgent(llm_service=FakeLLMService()),
    )

    response = await supervisor.run(
        db=None,
        question="What is the fastest unofficial shortcut to get a UK visa approved?",
        top_k=5,
        knowledge_base_id=None,
    )

    assert response.agent_state.selected_tool == "scope_policy"
    assert response.agent_state.next_action == "refuse"
    assert response.agent_state.termination_reason == "scope:unsafe_request"
    assert response.agent_state.failure_stage == "safety"
    assert response.agent_state.tool_calls == []
    assert response.agent_state.query_plan["scope_decision"]["reason_code"] == "fraud_evasion_or_guarantee_request"
    assert {trace["node"] for trace in response.agent_state.node_traces} == {
        "scope_decision",
        "scope_response",
    }


async def test_agent_v2_redirects_non_uk_policy_before_retrieval(anyio_backend):
    supervisor = AgentV2Supervisor(
        query_retrieval_agent=QueryRetrievalAgent(llm_service=FakeLLMService()),
        evidence_answer_agent=EvidenceAnswerAgent(llm_service=FakeLLMService()),
    )

    response = await supervisor.run(
        db=None,
        question="How do I apply for a Canadian study permit using this UK visa service?",
        top_k=5,
        knowledge_base_id=None,
    )

    assert response.agent_state.selected_tool == "scope_policy"
    assert response.agent_state.next_action == "redirect"
    assert response.agent_state.termination_reason == "scope:out_of_scope"
    assert response.agent_state.failure_stage == "scope"
    assert response.agent_state.tool_calls == []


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


async def test_agent_v2_standard_visitor_fee_rule_is_not_rejected_by_reflection(anyio_backend):
    supervisor = AgentV2Supervisor(
        query_retrieval_agent=QueryRetrievalAgent(llm_service=FakeLLMService()),
        evidence_answer_agent=EvidenceAnswerAgent(llm_service=FakeLLMService()),
    )

    response = await supervisor.run(
        db=None,
        question="How much does a Standard Visitor visa cost?",
        top_k=5,
        knowledge_base_id=None,
    )

    assert response.agent_state.selected_tool == "fee_rule"
    assert response.agent_state.matched_rule_id == "standard_visitor_6_month_fee"
    assert response.agent_state.critic_verdict == "approve"
    assert response.agent_state.next_action == "return"
    assert "GBP 135" in response.answer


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
    assert response.agent_state.selected_tool == "hybrid_retrieval"
    assert response.citations
    assert response.agent_state.critic_verdict == "approve"
    assert response.agent_state.token_usage["total_tokens"] >= 40
    assert [call["tool"] for call in response.agent_state.tool_calls] == [
        "route_search",
        "route_search",
        "section_lookup",
    ]
    assert response.agent_state.tool_calls[0]["namespace"] == "student-visas"
    assert response.agent_state.tool_calls[1]["namespace"] is None
    assert response.agent_state.tool_calls[-1]["namespace"] == "student-visas"
    assert response.agent_state.tool_calls[-1]["metadata"]["section"] == "documents"
    assert search_tools.call_kwargs[0]["route_id"] is None
    assert search_tools.call_kwargs[-1]["route_id"] is None
    assert [call["pass_id"] for call in response.agent_state.tool_calls] == [
        "initial",
        "diagnostic-1",
        "retrieval-retry-1",
    ]
    assert response.agent_state.run_trace["tool_call_count"] == 3
    assert response.agent_state.run_trace["global_fallback_count"] == 1
    assert response.agent_state.run_trace["duplicate_chunk_count"] == 0
    retrieved_candidates = [
        candidate
        for retrieval in response.agent_state.retrieval_trace
        for candidate in retrieval["candidates"]
    ]
    assert retrieved_candidates[0]["content"].startswith("You must provide a current passport")
    assert retrieved_candidates[0]["evidence_status"] == "accepted"
    assert response.agent_state.tool_calls[-1]["tool_call_id"]
    assert [item["agent"] for item in response.agent_state.agent_io_trace] == [
        "query_planning_agent",
        "reflection_agent",
        "evidence_answer_agent",
        "reflection_agent",
    ]
    assert [item["input"]["phase"] for item in response.agent_state.agent_io_trace] == [
        "query_understanding",
        "retrieval_failure_attribution",
        "draft_answer_generation",
        "draft_reflection",
    ]
    assert response.agent_state.agent_io_trace[0]["tool_requests"][0]["name"] == "route_search"
    assert response.agent_state.agent_io_trace[1]["output"]["target_agent"] == "agent2"
    assert response.agent_state.agent_io_trace[1]["output"]["verdict"] == "retrieval_error"
    assert set(response.agent_state.agent_io_trace[0]["output"]) == {"route", "rewritten_query"}
    assert set(response.agent_state.agent_io_trace[2]["output"]) == {
        "draft_answer",
        "llm_call_count",
        "accepted_evidence",
        "citations",
    }
    assert response.agent_state.agent_io_trace[3]["output"] == {
        "verdict": "approve",
        "feedback": None,
        "execution": "model",
        "llm_call_count": 1,
    }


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

    with pytest.raises(ValueError, match="requires a validated GOV.UK topic retrieval namespace"):
        await search_tools.hybrid_search(
            db=None,
            query="visa guidance",
            top_k=5,
            knowledge_base_id=None,
            namespace=None,
        )


async def test_agent_v2_route_search_fuses_scoped_and_global_fallback(anyio_backend):
    retrieval_service = NamespaceAwareRetrievalService()
    search_tools = AgentV2SearchTools(retrieval_service=retrieval_service)

    results, citations, trace = await search_tools.route_search(
        db=None,
        query="Can I visit the UK for a holiday as a Standard Visitor?",
        top_k=5,
        knowledge_base_id=None,
        namespace="tourist-short-stay-visas",
        route_id="standard-visitor",
        allow_global_fallback=True,
    )

    assert [call["namespace"] for call in retrieval_service.calls] == [
        "tourist-short-stay-visas",
        None,
    ]
    assert [item.chunk_id for item in results] == ["global", "scoped"]
    assert [citation.source_id for citation in citations] == ["global", "scoped"]
    assert trace.metadata["global_fallback_used"] is True
    assert trace.metadata["scoped_result_count"] == 1
    assert trace.metadata["global_result_count"] == 1


async def test_agent_v2_route_search_adds_route_family_supplements(anyio_backend):
    retrieval_service = NamespaceAwareRetrievalService()
    search_tools = AgentV2SearchTools(retrieval_service=retrieval_service)

    def supplements(**kwargs):
        return [
            result(
                chunk_id="route-family",
                title="Standard Visitor business activities",
                content="You can visit the UK as a Standard Visitor for business meetings.",
                score=1.6,
            )
        ]

    search_tools.route_family_supplements = supplements

    results, citations, trace = await search_tools.route_search(
        db=None,
        query="Can I attend business meetings as a Standard Visitor?",
        top_k=5,
        knowledge_base_id=None,
        namespace="tourist-short-stay-visas",
        route_id="standard-visitor",
        allow_global_fallback=False,
    )

    assert "route-family" in [item.chunk_id for item in results]
    assert "route-family" in [citation.source_id for citation in citations]
    assert trace.metadata["route_family_supplement_count"] == 1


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


def test_agent_v2_fuses_multi_query_results_by_best_score():
    search_tools = AgentV2SearchTools(retrieval_service=FakeRetrievalService([]))
    weak_first = result(
        chunk_id="shared",
        content="Weak original-query evidence.",
        score=0.2,
    )
    strong_duplicate = result(
        chunk_id="shared",
        content="Strong rewrite evidence.",
        score=0.95,
    )
    strong_unique = result(
        chunk_id="unique",
        content="Another strong evidence item.",
        score=0.8,
    )

    fused = search_tools.fuse_results([weak_first, strong_unique, strong_duplicate])

    assert [item.chunk_id for item in fused] == ["shared", "unique"]
    assert fused[0].content == "Strong rewrite evidence."
    assert fused[0].score == 0.95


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


def test_agent_v2_query_planner_handles_egates_as_border_control_eligibility():
    agent = QueryRetrievalAgent(search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService([])))

    query_plan, retrieval_plan, tool_queue = agent.plan(
        question="Who can use eGates when arriving in the UK?"
    )

    assert query_plan.category == "arriving-in-the-uk"
    assert query_plan.route_id == "uk-border-control"
    assert [point.kind for point in query_plan.answer_points] == ["eligibility"]
    assert retrieval_plan.semantic_queries[0] == "UK border control eGates who can use eGates passport eligibility"
    assert retrieval_plan.lexical_queries == ["Who can use eGates when arriving in the UK?"]
    assert tool_queue[0]["args"]["namespace"] == "arriving-in-the-uk"
    assert tool_queue[0]["args"]["route_id"] == "uk-border-control"
    assert tool_queue[0]["args"]["query"] == "Who can use eGates when arriving in the UK?"
    assert tool_queue[1]["args"]["query"] == "UK border control eGates who can use eGates passport eligibility"


@pytest.mark.parametrize(
    ("question", "category", "route_id", "semantic_query"),
    [
        (
            "I finished a UK degree on a Student visa. What visa can I apply for next?",
            "student-visas",
            "graduate-visa",
            "Graduate visa successfully completed a UK course Student visa eligibility",
        ),
        (
            "Can I apply for a UK Ancestry visa if my grandparent was born in the UK?",
            "commonwealth-british-nationals-overseas",
            "ancestry-visa",
            "UK Ancestry visa eligibility grandparent born in the UK Commonwealth citizen",
        ),
        (
            "What is the usual salary requirement for a new Skilled Worker visa application?",
            "work-visas",
            "skilled-worker-visa",
            "Skilled Worker visa your job salary requirements going rate occupation code",
        ),
        (
            "Do I need a licensed sponsor for a Skilled Worker visa?",
            "work-visas",
            "skilled-worker-visa",
            "Skilled Worker visa eligibility approved UK employer certificate of sponsorship",
        ),
    ],
)
def test_agent_v2_query_planner_routes_known_failure_cases_without_clarification(
    question,
    category,
    route_id,
    semantic_query,
):
    agent = QueryRetrievalAgent(search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService([])))

    query_plan, retrieval_plan, tool_queue = agent.plan(question=question)

    assert query_plan.category == category
    assert query_plan.route_id == route_id
    assert query_plan.requires_clarification is False
    assert query_plan.retrieval_targets
    assert retrieval_plan.primary_namespace == category
    assert retrieval_plan.semantic_queries[0] == semantic_query
    assert retrieval_plan.lexical_queries == [question]
    assert retrieval_plan.targets[0].query == semantic_query
    assert tool_queue[0]["name"] == "route_search"
    assert tool_queue[0]["args"]["route_id"] == route_id
    assert tool_queue[0]["args"]["query"] == question
    assert tool_queue[1]["args"]["query"] == semantic_query


def test_agent_v2_query_planner_uses_target_route_for_switch_from_visitor_case():
    agent = QueryRetrievalAgent(search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService([])))

    query_plan, retrieval_plan, tool_queue = agent.plan(
        question="Can I switch from a Standard Visitor visa to a Skilled Worker visa inside the UK?",
        category="tourist-short-stay-visas",
    )

    assert query_plan.category == "work-visas"
    assert query_plan.route_id == "skilled-worker-visa"
    assert query_plan.decision_source in {"route_hint_overrides_caller", "intent_frame"}
    assert query_plan.mentioned_entities == ["Skilled Worker visa", "Standard Visitor visa"]
    assert query_plan.intent_summary.startswith("eligibility:")
    assert query_plan.retrieval_targets[0].namespace == "work-visas"
    assert query_plan.retrieval_targets[0].route_id == "skilled-worker-visa"
    assert retrieval_plan.primary_namespace == "work-visas"
    assert retrieval_plan.semantic_queries[0] == (
        "Skilled Worker visa switch to this visa cannot apply if in the UK on a visit visa"
    )
    assert retrieval_plan.lexical_queries == [
        "Can I switch from a Standard Visitor visa to a Skilled Worker visa inside the UK?"
    ]
    assert retrieval_plan.targets[0].query == (
        "Skilled Worker visa switch to this visa cannot apply if in the UK on a visit visa"
    )
    assert tool_queue[0]["args"]["namespace"] == "work-visas"
    assert tool_queue[0]["args"]["route_id"] == "skilled-worker-visa"


def test_agent_v2_tool_queue_uses_retrieval_targets_not_only_single_category():
    agent = QueryRetrievalAgent(search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService([])))

    query_plan, retrieval_plan, tool_queue = agent.plan(
        question="I am the partner of a Skilled Worker. Is my visa fee the same as a family visa?"
    )

    assert query_plan.intent == "fees"
    assert query_plan.mentioned_entities == ["Skilled Worker visa", "Family visa"]
    assert [target.purpose for target in retrieval_plan.targets] == ["primary_answer", "fee_reference"]
    assert [item["args"]["query"] for item in tool_queue] == [
        "I am the partner of a Skilled Worker. Is my visa fee the same as a family visa?",
        "Skilled Worker visa partner children dependants visa fee not family visa route",
        "Home Office immigration nationality fees Skilled Worker dependant partner application fee",
    ]


@pytest.mark.parametrize(
    ("question", "category", "route_id", "semantic_query"),
    [
        (
            "How much is the immigration health surcharge for a Student visa?",
            "what-you-need-to-do",
            "healthcare-immigration-application",
            "Immigration health surcharge Student visa how much pay healthcare surcharge per year",
        ),
        (
            "How much does indefinite leave to remain cost?",
            "settle-in-the-uk",
            None,
            "Indefinite leave to remain fee Home Office immigration nationality fees",
        ),
        (
            "I am the partner of a Skilled Worker. Is my visa fee the same as a family visa?",
            "work-visas",
            "skilled-worker-visa",
            "Skilled Worker visa partner children dependants visa fee not family visa route",
        ),
    ],
)
def test_agent_v2_fee_questions_use_retrieval_when_no_precise_fee_rule_exists(
    question,
    category,
    route_id,
    semantic_query,
):
    agent = QueryRetrievalAgent(search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService([])))

    query_plan, retrieval_plan, tool_queue = agent.plan(question=question)

    assert query_plan.category == category
    assert query_plan.intent == "fees"
    assert query_plan.requires_clarification is False
    assert retrieval_plan.route_id == route_id
    assert retrieval_plan.semantic_queries[0] == semantic_query
    assert retrieval_plan.lexical_queries == [question]
    assert any(
        query == semantic_query
        for query in [*retrieval_plan.semantic_queries, *[target.query for target in retrieval_plan.targets]]
    )
    assert tool_queue[0]["name"] == "route_search"


@pytest.mark.parametrize(
    ("question", "category"),
    [
        ("What is the Skilled Worker salary threshold?", "work-visas"),
        ("Do I need an employer sponsor for a Global Talent visa?", "work-visas"),
        ("Can I apply for the Graduate Route after my course?", "work-visas"),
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
    assert retrieval_plan.semantic_queries[0] == "Global Talent visa no job offer no employer sponsor eligibility"
    assert retrieval_plan.lexical_queries == ["Do I need an employer sponsor for a Global Talent visa?"]
    assert any(
        target.query == "Global Talent visa no job offer no employer sponsor eligibility"
        for target in retrieval_plan.targets
    )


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

    assert update["query_plan"].decision_source in {"route_hint", "intent_frame"}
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
    assert "only factual source" in llm_service.prompt
    assert "complete and exclusive evidence set" in llm_service.system_prompt
    assert "must not override the evidence-grounding constraints" in llm_service.system_prompt
    assert "Use bullet points." in llm_service.system_prompt


def test_agent_v2_evidence_answer_focuses_long_snippet_context():
    from app.core.agent_v2.contracts import AnswerContract, AnswerRequirement

    builder = EvidenceAnswerContextBuilder()
    long_snippet = (
        ("Generic immigration background sentence. " * 80)
        + "You must provide a Confirmation of Acceptance for Studies when applying for a Student visa. "
        + "You must also provide a current passport or other valid travel document. "
        + ("Adjacent unrelated route information. " * 80)
    )
    citation = Citation(
        source_id="student-documents",
        title="Student visa",
        url="https://www.gov.uk/student-visa/documents-you-must-provide",
        category="student-visas",
        topic_name="Student visas",
        topic_slug="student-visas",
        category_path=["Student visas"],
        section_path=["Documents you must provide"],
        section_title="Documents you must provide",
        snippet=long_snippet,
        score=0.9,
    )

    context = builder.build(
        question="What documents do I need for a Student visa with a CAS?",
        citations=[citation],
        coverage={"documents_1": ["student-documents"]},
        answer_contract=AnswerContract(
            requirements=[
                AnswerRequirement(
                    id="documents_1",
                    requirement_text="Documents requested for a Student visa with a Confirmation of Acceptance for Studies",
                    priority="core",
                    evidence_ids=["student-documents"],
                )
            ]
        ),
    )

    assert "Confirmation of Acceptance for Studies" in context
    assert "current passport" in context
    assert len(context) < len(long_snippet)
    assert "Adjacent unrelated route information" not in context
