import pytest

from app.core.agent_v2.agents.evidence_answer import EvidenceAnswerAgent
from app.core.agent_v2.agents.query_retrieval import QueryRetrievalAgent
from app.core.agent_v2.supervisor import AgentV2Supervisor
from app.core.agent_v2.tools.search_tools import AgentV2SearchTools
from app.core.retrieval.service import RetrievalResult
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


class FakeLLMService:
    async def generate(self, **kwargs):
        return "You must provide a current passport and a Confirmation of Acceptance for Studies."


class CapturingLLMService:
    def __init__(self):
        self.prompt = ""

    async def generate(self, **kwargs):
        self.prompt = kwargs["prompt"]
        return "Grounded answer."


class EmptyThenCitedSearchTools(AgentV2SearchTools):
    def __init__(self):
        super().__init__(retrieval_service=FakeRetrievalService([]))
        self.calls = 0

    async def hybrid_search(self, **kwargs):
        self.calls += 1
        if self.calls == 1:
            return [], [], self._trace("hybrid_search", kwargs, 0)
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
        return [item], [citation], self._trace("hybrid_search", kwargs, 1)

    async def bm25_search(self, **kwargs):
        return [], [], self._trace("bm25_search", kwargs, 0)

    async def govuk_section_lookup(self, **kwargs):
        return [], [], self._trace("govuk_section_lookup", kwargs, 0)

    def _trace(self, tool, kwargs, count):
        from app.core.agent_v2.contracts import ToolCallTrace

        return ToolCallTrace(
            tool=tool,
            query=kwargs.get("query"),
            namespace=kwargs.get("namespace"),
            result_count=count,
        )


async def test_agent_v2_clarifies_missing_fee_facts(anyio_backend):
    supervisor = AgentV2Supervisor(
        query_retrieval_agent=QueryRetrievalAgent(search_tools=AgentV2SearchTools(retrieval_service=FakeRetrievalService([]))),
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


async def test_agent_v2_uses_fee_rule_when_facts_match(anyio_backend):
    supervisor = AgentV2Supervisor(evidence_answer_agent=EvidenceAnswerAgent(llm_service=FakeLLMService()))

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
        query_retrieval_agent=QueryRetrievalAgent(search_tools=search_tools),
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
    assert global_talent.route_namespace == "global-talent"
    assert global_talent.intent == "eligibility"
    assert right_to_rent.category == "what-you-need-to-do"
    assert right_to_rent.route_namespace == "prove-right-to-rent"
    assert right_to_rent.intent == "documents"
    assert appeal.category == "immigration-appeals"
    assert appeal.intent == "eligibility"


def test_agent_v2_retrieval_plan_prefers_route_namespace():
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

    assert retrieval_plan.primary_namespace == "global-talent"
    assert "Global Talent visa no job offer no employer sponsor eligibility" in retrieval_plan.semantic_queries


async def test_agent_v2_evidence_answer_keeps_all_guarded_evidence(anyio_backend):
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
    )

    assert draft.answer_type == "direct"
    assert len(evidence_pack.accepted_citations) == 7
    assert "Evidence 7" in llm_service.prompt
