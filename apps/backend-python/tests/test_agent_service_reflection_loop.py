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
    def __init__(self):
        self.calls = []

    async def query(self, **kwargs):
        self.calls.append(
            {
                "category": kwargs.get("category"),
                "namespace": kwargs.get("namespace"),
            }
        )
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


class ManyCitedRagService:
    async def query(self, **kwargs):
        citations = []
        for index in range(5):
            citations.append(
                Citation(
                    source_id=f"chunk-{index + 1}",
                    title=f"Student visa evidence {index + 1}",
                    url=f"https://www.gov.uk/student-visa/evidence-{index + 1}",
                    category="student-visas",
                    section_title="Documents you must provide",
                    snippet=f"Student visa evidence snippet {index + 1}.",
                    score=0.9 - (index * 0.05),
                )
            )
        return RAGQueryResponse(
            question=kwargs["question"],
            answer="You need several documents.",
            citations=citations,
            retrieval_count=len(citations),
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


class NamespaceFallbackRagService:
    def __init__(self):
        self.calls = []

    async def query(self, **kwargs):
        self.calls.append(
            {
                "category": kwargs.get("category"),
                "namespace": kwargs.get("namespace"),
            }
        )
        if kwargs.get("namespace"):
            return RAGQueryResponse(
                question=kwargs["question"],
                answer="I could not find enough relevant GOV.UK evidence to answer this reliably.",
                citations=[],
                retrieval_count=0,
                agent_state=AgentState(mode="rag"),
            )
        return RAGQueryResponse(
            question=kwargs["question"],
            answer="You can use the GOV.UK student visa guidance.",
            citations=[citation()],
            retrieval_count=1,
            agent_state=AgentState(mode="rag"),
        )


class AlternateNamespaceFallbackRagService:
    def __init__(self):
        self.calls = []

    async def query(self, **kwargs):
        self.calls.append(
            {
                "category": kwargs.get("category"),
                "namespace": kwargs.get("namespace"),
            }
        )
        if kwargs.get("namespace") == "settle-in-the-uk":
            return RAGQueryResponse(
                question=kwargs["question"],
                answer="I could not find enough relevant GOV.UK evidence to answer this reliably.",
                citations=[],
                retrieval_count=0,
                agent_state=AgentState(mode="rag"),
            )
        if kwargs.get("namespace") == "work-visas":
            work_citation = Citation(
                source_id="work-1",
                title="Skilled Worker visa",
                url="https://www.gov.uk/skilled-worker-visa",
                category="work-visas",
                section_title="Overview",
                snippet="You may be able to settle permanently in the UK after living in the UK on a Skilled Worker visa.",
                score=0.8,
            )
            return RAGQueryResponse(
                question=kwargs["question"],
                answer="Skilled Worker guidance links the route to settlement after living in the UK on the visa.",
                citations=[work_citation],
                retrieval_count=1,
                agent_state=AgentState(mode="rag"),
            )
        return RAGQueryResponse(
            question=kwargs["question"],
            answer="Global fallback should not be needed when alternate route evidence is enough.",
            citations=[citation()],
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


class RouteSpecificRagService:
    def __init__(self):
        self.calls = []

    async def query(self, **kwargs):
        self.calls.append(
            {
                "question": kwargs["question"],
                "category": kwargs.get("category"),
                "namespace": kwargs.get("namespace"),
            }
        )
        category = kwargs.get("category") or "what-you-need-to-do"
        route_evidence = {
            "immigration-appeals": (
                "Appeal against a visa or immigration decision",
                "Decision letter",
                "Your decision letter will usually tell you if you can ask for an appeal.",
            ),
            "ukrainian-nationals": (
                "Apply to the Homes for Ukraine Sponsorship Scheme",
                "Eligibility",
                "Homes for Ukraine lets eligible Ukrainian nationals apply to come to the UK with a sponsor.",
            ),
            "what-you-need-to-do": (
                "Prove your right to rent in England",
                "Share code",
                "You can use a share code to prove your right to rent to a landlord.",
            ),
            "asylum": (
                "Claim asylum in the UK",
                "Apply",
                "You should claim asylum when you arrive in the UK or as soon as possible.",
            ),
        }
        title, section_title, snippet = route_evidence.get(
            category,
            (
                "Route-specific GOV.UK guidance",
                "Eligibility",
                "Route-specific GOV.UK evidence supports this answer.",
            ),
        )
        return RAGQueryResponse(
            question=kwargs["question"],
            answer="The answer is based on route-specific GOV.UK evidence.",
            citations=[
                Citation(
                    source_id=f"{category}-1",
                    title=title,
                    url=f"https://www.gov.uk/{category}",
                    category=category,
                    section_title=section_title,
                    snippet=snippet,
                    score=0.85,
                )
            ],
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
async def test_agent_service_uses_retrieval_when_fee_rule_lacks_coverage(anyio_backend):
    assert anyio_backend == "asyncio"
    rag_service = CitedRagService()
    service = build_agent_service(rag_service=rag_service)

    response = await service.query(
        db=None,
        question="I want to join my fiance from outside the UK. How much does the family visa cost?",
        top_k=5,
    )

    assert rag_service.calls == [
        {"category": "family-visas", "namespace": "family-visas"},
    ]
    assert response.agent_state.selected_tool == "vector_retrieval"
    assert response.agent_state.matched_rule_id is None
    assert response.citations


@pytest.mark.anyio
async def test_agent_service_retrieves_for_graduate_outside_uk_question(anyio_backend):
    assert anyio_backend == "asyncio"
    rag_service = RouteSpecificRagService()
    service = build_agent_service(rag_service=rag_service)

    response = await service.query(
        db=None,
        question="Can I apply for the Graduate visa outside the UK?",
        top_k=5,
    )

    assert rag_service.calls
    assert response.agent_state.selected_tool == "vector_retrieval"
    assert response.agent_state.reflection_verdict == "approve"
    assert response.citations


@pytest.mark.anyio
async def test_agent_service_keeps_route_specific_evidence_for_student_child_dependant(anyio_backend):
    assert anyio_backend == "asyncio"
    rag_service = RouteSpecificRagService()
    service = build_agent_service(rag_service=rag_service)

    response = await service.query(
        db=None,
        question="Can I bring my child as a Student dependant?",
        top_k=5,
    )

    assert rag_service.calls[0]["category"] == "student-visas"
    assert response.agent_state.selected_tool == "vector_retrieval"
    assert response.agent_state.reflection_verdict == "approve"
    assert response.citations[0].category == "student-visas"


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("question", "expected_category"),
    [
        ("How do I claim asylum in the UK?", "asylum"),
        ("Can I ask for an administrative review after a Student visa refusal?", "immigration-appeals"),
        ("How long do I have to appeal a visa refusal decision letter?", "immigration-appeals"),
        ("Can I bring my child to the UK under a Ukraine scheme?", "ukrainian-nationals"),
        ("How do I prove my right to rent?", "what-you-need-to-do"),
        ("How much is the IHS for my visa application?", "what-you-need-to-do"),
    ],
)
async def test_agent_service_retrieves_route_specific_evidence_for_fast_failure_cases(
    anyio_backend,
    question,
    expected_category,
):
    assert anyio_backend == "asyncio"
    rag_service = RouteSpecificRagService()
    service = build_agent_service(rag_service=rag_service)

    response = await service.query(
        db=None,
        question=question,
        top_k=5,
    )

    assert rag_service.calls[0]["category"] == expected_category
    assert response.agent_state.selected_tool == "vector_retrieval"
    assert response.agent_state.reflection_verdict == "approve"
    assert response.citations[0].category == expected_category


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

    assert response.answer.startswith("I found some GOV.UK material")
    assert response.citations
    assert response.retrieval_count == 1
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
    assert response.retrieval_count == 0
    assert response.agent_state.reflection_verdict == "refuse_no_evidence"
    assert response.agent_state.reflection_checks["question_evidence_topic_mismatch"] is True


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
async def test_agent_service_preserves_more_than_three_vector_citations(anyio_backend):
    assert anyio_backend == "asyncio"
    service = build_agent_service(rag_service=ManyCitedRagService())

    response = await service.query(
        db=None,
        question="What documents do I need for a Student visa if I already have a CAS?",
        top_k=5,
    )

    assert response.retrieval_count == 5
    assert len(response.citations) == 5


@pytest.mark.anyio
async def test_agent_service_retries_global_retrieval_when_namespace_has_no_evidence(anyio_backend):
    assert anyio_backend == "asyncio"
    rag_service = NamespaceFallbackRagService()
    service = build_agent_service(rag_service=rag_service)

    response = await service.query(
        db=None,
        question="What documents do I need for a Student visa if I already have a CAS?",
        top_k=5,
    )

    assert rag_service.calls == [
        {"category": "student-visas", "namespace": "student-visas"},
        {"category": None, "namespace": None},
    ]
    assert response.citations
    assert response.agent_state.selected_namespace == "student-visas"


@pytest.mark.anyio
async def test_agent_service_tries_alternate_namespace_before_global_fallback(anyio_backend):
    assert anyio_backend == "asyncio"
    rag_service = AlternateNamespaceFallbackRagService()
    service = build_agent_service(rag_service=rag_service)

    response = await service.query(
        db=None,
        question="When can a Skilled Worker apply for indefinite leave to remain?",
        top_k=5,
    )

    assert rag_service.calls == [
        {"category": "settle-in-the-uk", "namespace": "settle-in-the-uk"},
        {"category": "work-visas", "namespace": "work-visas"},
    ]
    assert response.citations
    assert response.agent_state.selected_namespace == "settle-in-the-uk"
    assert response.agent_state.alternate_categories == ["work-visas"]
    assert response.agent_state.alternate_namespaces == ["work-visas"]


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
async def test_skilled_worker_documents_query_is_not_rewritten_to_cos_definition(anyio_backend):
    assert anyio_backend == "asyncio"
    rag_service = CapturingRagService()
    service = build_agent_service(rag_service=rag_service)

    response = await service.query(
        db=None,
        question="What documents do I need for a Skilled Worker visa with a certificate of sponsorship?",
        top_k=5,
    )

    assert rag_service.question == (
        "What documents must I provide for a Skilled Worker visa, including the "
        "certificate of sponsorship reference number, passport, and job information?"
    )
    assert "What is a certificate of sponsorship" not in rag_service.question
    assert response.question == (
        "What documents do I need for a Skilled Worker visa with a certificate of sponsorship?"
    )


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
    assert response.answer.startswith("I can answer this only from the retrieved GOV.UK evidence")
    assert "Check the cited GOV.UK page before applying" in response.answer
    assert response.citations
    assert response.agent_state.reflection_verdict == "approve"
    assert response.agent_state.reflection_attempt_count == 2
    assert response.agent_state.next_action == "return"
