import pytest

from app.core.agent.reflection.contracts import ReflectionVerdict
from app.core.agent.orchestrator import AgentOrchestrator
from app.core.agent.reflection.response_finalizer import AgentResponseFinalizer
from app.core.agent.service import AgentService, NO_EVIDENCE_ANSWER
from app.core.agent.tools.tool_executor import AgentToolExecutor
from app.schemas.chat import AgentState, RAGQueryResponse
from app.schemas.citation import Citation


@pytest.fixture
def anyio_backend():
    return "asyncio"


def citation() -> Citation:
    return Citation(
        source_id="chunk-1",
        title="Student visa",
        url="https://www.gov.uk/student-visa",
        category="student-visas",
        section_title="Documents you must provide",
        snippet="You must provide a current passport and a Confirmation of Acceptance for Studies.",
        score=0.9,
    )


def low_score_citation() -> Citation:
    item = citation()
    item.score = 0.05
    return item


class NoEvidenceRagService:
    async def query(self, **kwargs):
        return RAGQueryResponse(
            question=kwargs["question"],
            answer="You need several documents, but this answer has no evidence.",
            citations=[],
            retrieval_count=0,
            agent_state=AgentState(mode="rag"),
        )


class CitedRagService:
    async def query(self, **kwargs):
        return RAGQueryResponse(
            question=kwargs["question"],
            answer="You need several documents.",
            citations=[citation()],
            retrieval_count=1,
            agent_state=AgentState(mode="rag"),
        )


class LowEvidenceRagService:
    async def query(self, **kwargs):
        return RAGQueryResponse(
            question=kwargs["question"],
            answer="You need several documents, but the evidence match is weak.",
            citations=[low_score_citation()],
            retrieval_count=1,
            agent_state=AgentState(mode="rag"),
        )


class ReviseThenApproveReflectionAgent:
    def __init__(self):
        self.calls = 0

    def reflect(self, candidate):
        self.calls += 1
        if self.calls == 1:
            return ReflectionVerdict(
                decision="revise",
                checks={
                    "citation_supported": True,
                    "rule_exact": True,
                    "evidence_sufficient": True,
                    "missing_facts_resolved": True,
                    "unsupported_claims_found": True,
                },
                unsupported_claims=["answer contains claims not tied to snippets"],
                revision_instructions="Keep only claims supported by the attached GOV.UK evidence.",
            )
        return ReflectionVerdict(
            decision="approve",
            checks={
                "citation_supported": True,
                "rule_exact": True,
                "evidence_sufficient": True,
                "missing_facts_resolved": True,
                "unsupported_claims_found": False,
            },
        )


def build_agent_service(*, rag_service, reflection_agent=None) -> AgentService:
    return AgentService(
        orchestrator=AgentOrchestrator(
            tool_executor=AgentToolExecutor(rag_service=rag_service),
            response_finalizer=AgentResponseFinalizer(reflection_agent=reflection_agent),
        )
    )


@pytest.mark.anyio
async def test_agent_service_returns_no_evidence_fallback_for_uncited_vector_answer(anyio_backend):
    assert anyio_backend == "asyncio"
    service = build_agent_service(rag_service=NoEvidenceRagService())

    response = await service.query(
        db=None,
        question="What documents do I need for a Student visa if I already have a CAS?",
        top_k=5,
    )

    assert response.answer == NO_EVIDENCE_ANSWER
    assert response.citations == []
    assert response.retrieval_count == 0
    assert response.agent_state.selected_tool == "vector_retrieval"
    assert response.agent_state.reflection_verdict == "refuse_no_evidence"
    assert response.agent_state.next_action == "refuse_no_evidence"
    assert response.agent_state.evidence_sufficiency == "insufficient"


@pytest.mark.anyio
async def test_agent_service_returns_fallback_for_low_evidence_vector_answer(anyio_backend):
    assert anyio_backend == "asyncio"
    service = build_agent_service(rag_service=LowEvidenceRagService())

    response = await service.query(
        db=None,
        question="What documents do I need for a Student visa if I already have a CAS?",
        top_k=5,
    )

    assert response.answer == NO_EVIDENCE_ANSWER
    assert response.citations == []
    assert response.retrieval_count == 0
    assert response.agent_state.reflection_verdict == "refuse_no_evidence"
    assert response.agent_state.evidence_sufficiency == "insufficient"


@pytest.mark.anyio
async def test_agent_service_runs_one_bounded_revise_pass(anyio_backend):
    assert anyio_backend == "asyncio"
    reflection_agent = ReviseThenApproveReflectionAgent()
    service = build_agent_service(
        rag_service=CitedRagService(),
        reflection_agent=reflection_agent,
    )

    response = await service.query(
        db=None,
        question="What documents do I need for a Student visa if I already have a CAS?",
        top_k=5,
    )

    assert reflection_agent.calls == 2
    assert response.answer.startswith("I revised this answer")
    assert "Supported evidence:" in response.answer
    assert response.citations
    assert response.agent_state.reflection_verdict == "approve"
    assert response.agent_state.reflection_attempt_count == 2
    assert response.agent_state.next_action == "return"
