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


class DuplicateCitedRagService:
    async def query(self, **kwargs):
        first = citation()
        duplicate = citation()
        duplicate.source_id = "chunk-duplicate"
        second = Citation(
            source_id="chunk-2",
            title="Student visa",
            url="https://www.gov.uk/student-visa/documents-you-must-provide",
            category="student-visas",
            section_title="Documents you must provide",
            snippet="You must provide documents before applying.",
            score=0.8,
        )
        return RAGQueryResponse(
            question=kwargs["question"],
            answer="You need several documents.",
            citations=[first, duplicate, second],
            retrieval_count=3,
            agent_state=AgentState(mode="rag"),
        )


class InsufficientEvidenceCitedRagService:
    async def query(self, **kwargs):
        weak = Citation(
            source_id="settlement-1",
            title="EU Settlement Scheme",
            url="https://www.gov.uk/settled-status-eu-citizens-families",
            category="settle-in-the-uk",
            section_title="Overview",
            snippet="You may be eligible for settled status.",
            score=0.8,
        )
        return RAGQueryResponse(
            question=kwargs["question"],
            answer="The available GOV.UK evidence is not enough to answer reliably about visas for moving to Mars.",
            citations=[weak],
            retrieval_count=1,
            agent_state=AgentState(mode="rag"),
        )


class CapturingRagService:
    def __init__(self):
        self.question = None

    async def query(self, **kwargs):
        self.question = kwargs["question"]
        return RAGQueryResponse(
            question=kwargs["question"],
            answer="You can apply for a Student visa if you have a CAS and meet the other requirements.",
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
async def test_agent_service_clarification_answer_names_next_missing_fact(anyio_backend):
    assert anyio_backend == "asyncio"
    service = build_agent_service(rag_service=CitedRagService())

    response = await service.query(
        db=None,
        question="How much does a family visa cost?",
        top_k=5,
    )

    assert response.agent_state.selected_tool == "clarification"
    assert response.agent_state.next_question == "What is your relationship to the person you want to join in the UK?"
    assert response.agent_state.next_question in response.answer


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
async def test_agent_service_falls_back_when_answer_admits_insufficient_evidence(anyio_backend):
    assert anyio_backend == "asyncio"
    service = build_agent_service(rag_service=InsufficientEvidenceCitedRagService())

    response = await service.query(
        db=None,
        question="What UK visa lets me move to Mars for settlement?",
        top_k=5,
    )

    assert response.answer == NO_EVIDENCE_ANSWER
    assert response.citations == []
    assert response.agent_state.reflection_verdict == "refuse_no_evidence"


@pytest.mark.anyio
async def test_agent_service_deduplicates_vector_citations(anyio_backend):
    assert anyio_backend == "asyncio"
    service = build_agent_service(rag_service=DuplicateCitedRagService())

    response = await service.query(
        db=None,
        question="What documents do I need for a Student visa if I already have a CAS?",
        top_k=5,
    )

    assert response.retrieval_count == 2
    assert [citation.url for citation in response.citations] == [
        "https://www.gov.uk/student-visa",
        "https://www.gov.uk/student-visa/documents-you-must-provide",
    ]


@pytest.mark.anyio
async def test_student_cas_followup_uses_focused_eligibility_retrieval_query(anyio_backend):
    assert anyio_backend == "asyncio"
    rag_service = CapturingRagService()
    service = build_agent_service(rag_service=rag_service)

    response = await service.query(
        db=None,
        question="Yes, I have a CAS from my university.",
        top_k=5,
        category="student-visas",
        known_facts={"has_cas": True},
        prior_intent="eligibility",
    )

    assert rag_service.question == "Can I apply for a Student visa if I have a CAS from my university?"
    assert response.question == "Yes, I have a CAS from my university."
    assert response.agent_state.extracted_facts["has_cas"] is True


@pytest.mark.anyio
async def test_skilled_worker_followup_uses_focused_eligibility_retrieval_query(anyio_backend):
    assert anyio_backend == "asyncio"
    rag_service = CapturingRagService()
    service = build_agent_service(rag_service=rag_service)

    response = await service.query(
        db=None,
        question="I know the salary and occupation code for the role.",
        top_k=5,
        category="work-visas",
        known_facts={"has_job_offer_or_sponsor": True, "has_salary": True, "has_occupation_code": True},
        prior_intent="eligibility",
    )

    assert rag_service.question == (
        "Am I eligible for a Skilled Worker visa if I have a job offer from a UK licensed sponsor "
        "and I know the salary and occupation code for the role?"
    )
    assert response.question == "I know the salary and occupation code for the role."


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
