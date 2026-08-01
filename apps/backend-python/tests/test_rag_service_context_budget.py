import pytest

from app.core.rag.citation_builder import CitationBuilder
from app.core.rag.context_selector import RAGContextSelector
from app.core.rag.evidence_guard import RAGEvidenceGuard
from app.core.rag.prompts import RAG_SYSTEM_PROMPT
from app.core.rag.route_hints import RAGRouteHintResolver
from app.core.rag.service import RAGService
from app.core.retrieval.grounding import RetrievalGroundingAdvisor
from app.core.retrieval.service import RetrievalResult, RetrievalSearchResponse


@pytest.fixture
def anyio_backend():
    return "asyncio"


class CapturingLLMService:
    def __init__(self):
        self.prompt = ""
        self.system_prompt = ""

    async def generate(self, *, prompt: str, system_prompt: str):
        self.prompt = prompt
        self.system_prompt = system_prompt
        return "Grounded answer."


class ManyResultRetrievalService:
    async def search_with_trace(self, **kwargs):
        results = [
            RetrievalResult(
                chunk_id=f"chunk-{index}",
                document_id=f"doc-{index}",
                title=f"Evidence {index}",
                url=f"https://www.gov.uk/evidence-{index}",
                category="test",
                topic_name="Test topic",
                topic_slug="test-topic",
                category_path=["Test topic"],
                section_path=[f"Section {index}"],
                section_title=f"Section {index}",
                content=f"Context body {index}.",
                score=1.0 - (index * 0.01),
            )
            for index in range(1, 11)
        ]
        return RetrievalSearchResponse(results=results, trace={"reranked_candidates": []})


class CapturingRetrievalService:
    def __init__(self):
        self.kwargs = {}

    async def search_with_trace(self, **kwargs):
        self.kwargs = kwargs
        results = [
            RetrievalResult(
                chunk_id="global-talent",
                document_id="global-talent-doc",
                title="Global Talent visa",
                url="https://www.gov.uk/global-talent",
                category="work-visas",
                topic_name="Work in the UK",
                topic_slug="global-talent",
                category_path=["Work in the UK", "Global Talent visa"],
                section_path=["Global Talent visa", "Eligibility"],
                section_title="Eligibility",
                content="You can apply for a Global Talent visa if you are a leader or potential leader.",
                score=0.9,
            )
        ]
        return RetrievalSearchResponse(results=results, trace={"reranked_candidates": []})


def test_rag_route_hint_resolver_maps_high_confidence_routes():
    resolver = RAGRouteHintResolver()

    assert resolver.resolve("Do I need a sponsor for Global Talent?").namespace == "global-talent"
    assert resolver.resolve("How can I prove my right to rent?").namespace == "prove-right-to-rent"
    assert resolver.resolve("Can a Ukrainian national apply under Homes for Ukraine?").category == "ukrainian-nationals"
    assert resolver.resolve("What documents do I need for a Skilled Worker visa?").category is None
    assert resolver.resolve("When can a Skilled Worker apply for ILR?").category == "settle-in-the-uk"


@pytest.mark.anyio
async def test_rag_service_applies_route_hint_to_standard_rag_retrieval(anyio_backend):
    assert anyio_backend == "asyncio"
    llm_service = CapturingLLMService()
    retrieval_service = CapturingRetrievalService()
    service = RAGService.__new__(RAGService)
    service.retrieval_service = retrieval_service
    service.llm_service = llm_service
    service.citation_builder = CitationBuilder()
    service.grounding_advisor = RetrievalGroundingAdvisor()
    service.evidence_guard = RAGEvidenceGuard()
    service.route_hint_resolver = RAGRouteHintResolver()

    response = await service.query(db=None, question="Do I need an employer sponsor for a Global Talent visa?", top_k=10)

    assert retrieval_service.kwargs["category"] == "work-visas"
    assert retrieval_service.kwargs["namespace"] == "work-visas"
    assert response.agent_state.selected_namespace == "work-visas"


@pytest.mark.anyio
async def test_rag_service_applies_final_evidence_budget_for_prompt(anyio_backend):
    assert anyio_backend == "asyncio"
    llm_service = CapturingLLMService()
    service = RAGService.__new__(RAGService)
    service.retrieval_service = ManyResultRetrievalService()
    service.llm_service = llm_service
    service.citation_builder = CitationBuilder()
    service.grounding_advisor = RetrievalGroundingAdvisor()
    service.evidence_guard = RAGEvidenceGuard()

    response = await service.query(db=None, question="What does the evidence say?", top_k=10)

    assert response.retrieval_count == 5
    assert len(response.citations) == 5
    assert llm_service.system_prompt == RAG_SYSTEM_PROMPT
    assert "Evidence 5" in llm_service.prompt
    assert "Evidence 6" not in llm_service.prompt
    assert "GOV.UK snippets:" in llm_service.prompt
    assert "Identify which snippet lines directly support" in llm_service.prompt


@pytest.mark.anyio
async def test_rag_service_appends_mandatory_output_instruction_last(anyio_backend):
    assert anyio_backend == "asyncio"
    llm_service = CapturingLLMService()
    service = RAGService.__new__(RAGService)
    service.retrieval_service = ManyResultRetrievalService()
    service.llm_service = llm_service
    service.citation_builder = CitationBuilder()
    service.grounding_advisor = RetrievalGroundingAdvisor()
    service.evidence_guard = RAGEvidenceGuard()

    instruction = "Return exactly one option label: A, B, C, or D."
    await service.query(
        db=None,
        question="What does the evidence say?",
        top_k=10,
        output_instruction=instruction,
    )

    assert llm_service.prompt.endswith(instruction)
    assert "Final response format (mandatory):" in llm_service.prompt
    assert "Follow this process before writing the final answer" not in llm_service.prompt


@pytest.mark.anyio
async def test_rag_service_generates_grounded_no_evidence_answer_when_guard_filters_all_results(anyio_backend):
    assert anyio_backend == "asyncio"
    llm_service = CapturingLLMService()
    service = RAGService.__new__(RAGService)
    service.retrieval_service = CapturingRetrievalService()
    service.llm_service = llm_service
    service.citation_builder = CitationBuilder()
    service.grounding_advisor = RetrievalGroundingAdvisor()
    service.evidence_guard = RAGEvidenceGuard()
    service.route_hint_resolver = RAGRouteHintResolver()

    response = await service.query(
        db=None,
        question="How can I prove my right to rent to a landlord in England?",
        top_k=10,
    )

    assert response.retrieval_count == 0
    assert response.citations == []
    assert "No relevant GOV.UK evidence was retrieved for this question." in llm_service.prompt
    assert "If no snippet directly supports the question at all" in llm_service.prompt


class RouteMixedRetrievalService:
    async def search_with_trace(self, **kwargs):
        noisy = [
            RetrievalResult(
                chunk_id=f"noise-{index}",
                document_id=f"noise-doc-{index}",
                title="Student visa",
                url=f"https://www.gov.uk/student-visa/noise-{index}",
                category="study-visas",
                topic_name="Study in the UK",
                topic_slug="study-visas",
                category_path=["Study in the UK", "Student visa"],
                section_path=["Student visa", "Eligibility"],
                section_title="Eligibility",
                content="You can apply for a Student visa to study in the UK with a Confirmation of Acceptance for Studies.",
                score=1.0 - (index * 0.01),
            )
            for index in range(1, 7)
        ]
        direct = RetrievalResult(
            chunk_id="graduate-direct",
            document_id="graduate-doc",
            title="Graduate visa",
            url="https://www.gov.uk/graduate-visa",
            category="study-visas",
            topic_name="Study in the UK",
            topic_slug="study-visas",
            category_path=["Study in the UK", "Graduate visa"],
            section_path=["Graduate visa", "Apply"],
            section_title="Eligibility",
            content="You must be in the UK when you apply for a Graduate visa.",
            score=0.5,
        )
        results = [*noisy, direct]
        return RetrievalSearchResponse(results=results, trace={"reranked_candidates": []})


@pytest.mark.anyio
async def test_rag_service_budget_includes_lower_ranked_direct_evidence(anyio_backend):
    assert anyio_backend == "asyncio"
    llm_service = CapturingLLMService()
    service = RAGService.__new__(RAGService)
    service.retrieval_service = RouteMixedRetrievalService()
    service.llm_service = llm_service
    service.citation_builder = CitationBuilder()
    service.grounding_advisor = RetrievalGroundingAdvisor()
    service.evidence_guard = RAGEvidenceGuard()

    response = await service.query(db=None, question="Can I apply for the Graduate visa outside the UK?", top_k=10)

    assert response.retrieval_count == 5
    assert "Graduate visa" in llm_service.prompt
    assert "You must be in the UK" in llm_service.prompt


def test_context_selector_keeps_lower_ranked_direct_fee_section():
    selector = RAGContextSelector()
    noisy = [
        RetrievalResult(
            chunk_id=f"noise-{index}",
            document_id=f"noise-doc-{index}",
            title="Family visas: apply, extend or switch",
            url=f"https://www.gov.uk/uk-family-visa/noise-{index}",
            category="family-visas",
            topic_name="Family in the UK",
            topic_slug="family-visas",
            category_path=["Family in the UK", "Family visas"],
            section_path=["Family visas", "Extending your family visa"],
            section_title="Extending your family visa",
            content="You can apply to extend your stay with your family member.",
            score=1.0 - (index * 0.01),
        )
        for index in range(1, 7)
    ]
    fee = RetrievalResult(
        chunk_id="fee-direct",
        document_id="fee-doc",
        title="Family visas: apply, extend or switch",
        url="https://www.gov.uk/uk-family-visa",
        category="family-visas",
        topic_name="Family in the UK",
        topic_slug="family-visas",
        category_path=["Family in the UK", "Family visas"],
        section_path=["Family visas", "Fees"],
        section_title="Fees",
        content="How much it costs depends on who you're joining and how you apply. Apply outside the UK.",
        score=0.5,
    )

    selected = selector.select(
        question="How much does a family visa cost?",
        results=[*noisy, fee],
        limit=6,
    )

    assert fee in selected
