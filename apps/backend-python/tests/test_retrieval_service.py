import asyncio
from types import SimpleNamespace

import pytest

from app.core.rag.service import RAGService
from app.core.retrieval.pipeline import RetrievalEvidenceSelector, RetrievalPipelineConfig
from app.core.agent_v2.contracts import RetrievalProfile
from app.core.retrieval.query_expansion import build_retrieval_query, expand_retrieval_query
from app.core.retrieval.reranker import RetrievalReranker
from app.core.retrieval.namespaces import RetrievalNamespaceRegistry
from app.core.retrieval.route_support import RouteEvidenceMatcher
from app.core.retrieval.service import RetrievalResult, RetrievalService
from app.schemas.citation import Citation
from app.schemas.chat import RAGQueryRequest


def test_title_boost_prefers_named_worker_route():
    reranker = RetrievalReranker()

    seasonal_worker_boost = reranker._title_boost(
        "What can I do on a Seasonal Worker visa?",
        "Seasonal Worker visa",
    )
    skilled_worker_boost = reranker._title_boost(
        "What can I do on a Seasonal Worker visa?",
        "Skilled Worker visa",
    )

    assert seasonal_worker_boost > skilled_worker_boost


def test_title_boost_penalizes_family_permit_for_family_visa_query():
    reranker = RetrievalReranker()

    family_visa_boost = reranker._title_boost(
        "How much does a family visa cost?",
        "Family visas: apply, extend or switch",
    )
    family_permit_boost = reranker._title_boost(
        "How much does a family visa cost?",
        "Apply for an EU Settlement Scheme family permit",
    )

    assert family_visa_boost > family_permit_boost


def test_title_boost_maps_visitor_visa_toward_standard_visitor():
    reranker = RetrievalReranker()

    standard_visitor_boost = reranker._title_boost(
        "Can I use a visitor visa for a holiday?",
        "Standard Visitor visa",
    )
    unrelated_boost = reranker._title_boost(
        "Can I use a visitor visa for a holiday?",
        "Student visa",
    )

    assert standard_visitor_boost > unrelated_boost


def test_rrf_is_normalized_and_has_a_bounded_default_contribution():
    reranker = RetrievalReranker()

    assert reranker._normalized_rrf_score(1, 1) == pytest.approx(1.0)
    assert reranker._normalized_rrf_score(None, None) == 0.0

    without_ranks = reranker.score(
        query="How long can I stay?",
        title="How long you can stay",
        distance=0.30,
        vector_rank=None,
        bm25_rank=None,
        bm25_score=4.8,
        content="You can stay for a limited period.",
    )
    rank_eighteen_in_both_channels = reranker.score(
        query="How long can I stay?",
        title="How long you can stay",
        distance=0.30,
        vector_rank=18,
        bm25_rank=18,
        bm25_score=4.8,
        content="You can stay for a limited period.",
    )

    assert rank_eighteen_in_both_channels - without_ranks == pytest.approx(0.0626, abs=0.0001)
    assert rank_eighteen_in_both_channels - without_ranks <= 0.08


def test_rrf_weight_can_be_disabled_by_retrieval_profile():
    reranker = RetrievalReranker()
    profile = SimpleNamespace(
        vector_weight=0.7,
        bm25_weight=0.2,
        rrf_weight=0.0,
        metadata_weight=1.0,
        passage_weight=1.0,
    )

    with_ranks = reranker.score(
        query="How long can I stay?",
        title="How long you can stay",
        distance=0.30,
        vector_rank=1,
        bm25_rank=1,
        bm25_score=4.8,
        retrieval_profile=profile,
    )
    without_ranks = reranker.score(
        query="How long can I stay?",
        title="How long you can stay",
        distance=0.30,
        bm25_score=4.8,
        retrieval_profile=profile,
    )

    assert with_ranks == without_ranks


def test_query_expansion_covers_right_to_work_and_medical_visitor_queries():
    right_to_work = expand_retrieval_query(
        "Can a British or Irish passport be expired and still prove right to work?"
    )
    medical = expand_retrieval_query(
        "I need private medical treatment in the UK for a few months."
    )

    assert "Prove your right to work to an employer" in right_to_work
    assert "current or expired" in right_to_work
    assert "Visit the UK as a Standard Visitor visit for medical reasons" in medical
    assert "private medical treatment" in medical


def test_retrieval_query_uses_expansion_only_for_candidate_recall():
    question = (
        "If I am a Homes for Ukraine sponsor applying on behalf of someone, "
        "what online form and passport upload steps are required?"
    )

    retrieval_query = build_retrieval_query(question)

    assert retrieval_query.original == question
    assert retrieval_query.expanded != question
    assert "Homes for Ukraine scheme eligibility" in retrieval_query.expanded


def test_reranker_prefers_right_to_work_over_adjacent_share_code_pages():
    reranker = RetrievalReranker()

    right_to_work = reranker.score(
        query="If I am not a British or Irish citizen, how can I prove my right to work to an employer?",
        title="Prove your right to work to an employer",
        distance=0.45,
        section_title="Overview",
        section_path=["Prove your right to work to an employer", "Overview"],
        content="You can prove your right to work with a share code or eligible immigration documents.",
    )
    adjacent = reranker.score(
        query="If I am not a British or Irish citizen, how can I prove my right to work to an employer?",
        title="Prove your right to rent in England",
        distance=0.45,
        section_title="Overview",
        section_path=["Prove your right to rent in England", "Overview"],
        content="You can use a share code to prove your immigration status.",
    )

    assert right_to_work > adjacent


def test_reranker_prefers_standard_visitor_medical_page():
    reranker = RetrievalReranker()

    medical = reranker.score(
        query="I need private medical treatment in the UK for a few months. Is that something a Standard Visitor can cover?",
        title="Visit the UK as a Standard Visitor: Visit for medical reasons",
        distance=0.42,
        section_title="Visit for medical reasons",
        section_path=["Visit the UK as a Standard Visitor", "Visit for medical reasons"],
        content="You can visit the UK for up to 6 months to have private medical treatment.",
    )
    generic = reranker.score(
        query="I need private medical treatment in the UK for a few months. Is that something a Standard Visitor can cover?",
        title="Visit the UK as a Standard Visitor: Business activities",
        distance=0.42,
        section_title="Business activities",
        section_path=["Visit the UK as a Standard Visitor", "Business activities"],
        content="You can visit the UK for meetings and conferences.",
    )

    assert medical > generic


def test_reranker_uses_topic_and_section_metadata():
    reranker = RetrievalReranker()

    topic_score = reranker.score(
        query="Can I work in the UK as a skilled worker?",
        title="Eligibility",
        distance=0.3,
        topic_name="Work in the UK",
        section_title="Skilled Worker visa",
        category_path=["Work in the UK", "Skilled Worker visa"],
        section_path=["Skilled Worker visa", "Eligibility"],
    )
    unrelated_score = reranker.score(
        query="Can I work in the UK as a skilled worker?",
        title="Eligibility",
        distance=0.3,
        topic_name="Visit the UK",
        section_title="Standard Visitor visa",
        category_path=["Visit the UK", "Standard Visitor visa"],
        section_path=["Standard Visitor visa", "Visit to study"],
    )

    assert topic_score > unrelated_score


def test_section_path_boost_prefers_specific_route_section():
    reranker = RetrievalReranker()

    skilled_score = reranker.score(
        query="What documents do I need for a Skilled Worker visa?",
        title="Documents you must provide",
        distance=0.35,
        topic_name="Work in the UK",
        section_title="Documents you must provide",
        category_path=["Work in the UK", "Skilled Worker visa"],
        section_path=["Skilled Worker visa", "Documents you must provide"],
    )
    seasonal_score = reranker.score(
        query="What documents do I need for a Skilled Worker visa?",
        title="Documents you must provide",
        distance=0.35,
        topic_name="Work in the UK",
        section_title="Documents you must provide",
        category_path=["Work in the UK", "Seasonal Worker visa"],
        section_path=["Seasonal Worker visa", "Documents you must provide"],
    )

    assert skilled_score > seasonal_score


@pytest.mark.parametrize(
    "namespace",
    [
        "work-visas",
        "student-visas",
        "tourist-short-stay-visas",
        "what-you-need-to-do",
        "commonwealth-british-nationals-overseas",
    ],
)
def test_retrieval_service_never_adds_global_lexical_candidates_to_scoped_search(namespace):
    service = RetrievalService.__new__(RetrievalService)

    assert service._lexical_candidate_categories(namespace) == [namespace]
    assert service._lexical_candidate_categories(None) == [None]


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        (
            "When can a Skilled Worker apply for indefinite leave to remain?",
            ["Indefinite leave to remain if you have a Skilled Worker visa"],
        ),
        (
            "Can I appeal if my UK visa application was refused?",
            ["Appeal against a visa or immigration decision"],
        ),
        ("Do I need a sponsor for Global Talent?", ["Global Talent visa"]),
        ("How do I prove my right to rent?", ["Prove your right to rent"]),
        ("What documents do I need for a Student visa?", []),
    ],
)
def test_route_title_discovery_is_bounded_to_known_route_identity(query, expected):
    service = RetrievalService.__new__(RetrievalService)

    assert service._route_title_markers(query) == expected


def test_exact_route_title_candidates_receive_a_bounded_ranking_boost():
    service = RetrievalService.__new__(RetrievalService)

    assert service._route_title_boost("route-page", {"route-page"}) == 0.5
    assert service._route_title_boost("adjacent-page", {"route-page"}) == 0.0


def test_canonical_route_identity_is_validated_and_receives_stronger_boost():
    service = RetrievalService.__new__(RetrievalService)

    assert service._normalize_route_id(" Global-Talent ") == "global-talent"
    assert service._normalize_route_id("../../global-talent") is None
    assert service._route_identity_boost("route-page", {"route-page"}) == 0.75
    assert service._route_identity_boost("adjacent-page", {"route-page"}) == 0.0


def test_final_candidate_gate_rejects_weak_dense_and_lexical_route_boost():
    service = RetrievalService.__new__(RetrievalService)
    weak_route_child = _retrieval_result(
        "paid-engagement",
        "https://www.gov.uk/standard-visitor/paid-engagement-event",
    )
    weak_route_child.vector_rank = 22
    weak_route_child.bm25_rank = 30

    assert service._passes_final_candidate_gate(
        result=weak_route_child,
        route_id="standard-visitor",
        constraint_ids=set(),
    ) is False


def test_final_candidate_gate_keeps_strong_bm25_or_exact_route_hits():
    service = RetrievalService.__new__(RetrievalService)
    strong_bm25 = _retrieval_result(
        "student-documents",
        "https://www.gov.uk/student-visa/documents-you-must-provide",
    )
    strong_bm25.vector_rank = 28
    strong_bm25.bm25_rank = 1
    exact_route = _retrieval_result("visitor-overview", "https://www.gov.uk/standard-visitor")
    exact_route.vector_rank = 30
    exact_route.bm25_rank = 40

    assert service._passes_final_candidate_gate(
        result=strong_bm25,
        route_id="student-visa",
        constraint_ids=set(),
    ) is True
    assert service._passes_final_candidate_gate(
        result=exact_route,
        route_id="standard-visitor",
        constraint_ids=set(),
    ) is True


def test_namespace_registry_rejects_unknown_values_without_converting_them_to_global():
    registry = RetrievalNamespaceRegistry()

    assert registry.normalize("global-talent") is None
    assert registry.normalize("student-visas") == "student-visas"
    assert registry.normalize("invented-route") is None
    assert registry.primary(route_namespace="invented-route", category_namespace="work-visas") == "work-visas"


def test_retrieval_pipeline_uses_explicit_bounded_stage_limits():
    config = RetrievalPipelineConfig()

    assert config.vector_candidate_limit == 30
    assert config.bm25_candidate_limit == 40
    assert config.rerank_limit == 8
    assert config.evidence_limit == 5


def test_retrieval_profile_limits_override_default_stage_limits():
    service = RetrievalService.__new__(RetrievalService)
    profile = RetrievalProfile(
        name="fee_or_deadline",
        vector_weight=0.2,
        bm25_weight=0.5,
        metadata_weight=0.2,
        passage_weight=0.1,
        constraint_weight=0.1,
        vector_candidate_limit=11,
        bm25_candidate_limit=13,
        rerank_limit=3,
    )

    assert service._profile_limit(profile, "vector_candidate_limit", 30) == 11
    assert service._profile_limit(profile, "bm25_candidate_limit", 40) == 13
    assert service._profile_limit(profile, "rerank_limit", 8) == 3


def test_final_selection_does_not_backfill_from_below_rerank_limit():
    inside_rejected = _retrieval_result("inside-rejected", "https://www.gov.uk/inside-rejected")
    inside_selected = _retrieval_result("inside-selected", "https://www.gov.uk/inside-selected")
    outside_selected = _retrieval_result("outside-selected", "https://www.gov.uk/outside-selected")

    selected = RetrievalService._select_from_rerank_window(
        reranked=[inside_rejected, inside_selected, outside_selected],
        gate_pass_by_id={
            "inside-rejected": False,
            "inside-selected": True,
            "outside-selected": True,
        },
        result_limit=2,
        rerank_limit=2,
    )

    assert [result.chunk_id for result in selected] == ["inside-selected"]


def test_retrieval_candidate_merge_deduplicates_vector_and_bm25_rows():
    service = RetrievalService.__new__(RetrievalService)
    vector = SimpleNamespace(id="shared", source="vector")
    lexical_duplicate = SimpleNamespace(id="shared", source="bm25")
    lexical_only = SimpleNamespace(id="lexical", source="bm25")

    merged = service._merge_candidate_rows(
        vector_rows=[vector],
        lexical_rows=[lexical_duplicate, lexical_only],
    )

    assert list(merged) == ["shared", "lexical"]
    assert merged["shared"].source == "vector"


def test_evidence_selector_enforces_budget_and_source_diversity():
    selector = RetrievalEvidenceSelector(
        RetrievalPipelineConfig(evidence_limit=3, max_evidence_per_url=1)
    )
    results = [
        _retrieval_result("one", "https://www.gov.uk/a"),
        _retrieval_result("two", "https://www.gov.uk/a"),
        _retrieval_result("three", "https://www.gov.uk/b"),
        _retrieval_result("four", "https://www.gov.uk/c"),
    ]

    assert [
        result.chunk_id
        for result in selector.select(question="work guidance", results=results)
    ] == ["one", "three", "four"]


def test_evidence_selector_prefers_exact_route_identity_within_budget():
    selector = RetrievalEvidenceSelector(
        RetrievalPipelineConfig(evidence_limit=1, max_evidence_per_url=1)
    )
    adjacent = _retrieval_result_with_content(
        "adjacent",
        "https://www.gov.uk/seasonal-worker-visa",
        title="Seasonal Worker visa",
        content="Seasonal Worker applicants can do horticulture work.",
    )
    target = _retrieval_result_with_content(
        "target",
        "https://www.gov.uk/skilled-worker-visa/your-job",
        title="Skilled Worker visa: Your job",
        content="You must meet the Skilled Worker salary requirements.",
    )

    selected = selector.select(
        question="What salary requirements apply for a Skilled Worker visa?",
        results=[adjacent, target],
        route_id="skilled-worker-visa",
    )

    assert [result.chunk_id for result in selected] == ["target"]


def _retrieval_result(chunk_id: str, url: str) -> RetrievalResult:
    return _retrieval_result_with_content(chunk_id, url, title=chunk_id, content=chunk_id)


def _retrieval_result_with_content(
    chunk_id: str,
    url: str,
    *,
    title: str,
    content: str,
) -> RetrievalResult:
    return RetrievalResult(
        chunk_id=chunk_id,
        document_id=f"doc-{chunk_id}",
        title=title,
        url=url,
        category="work-visas",
        topic_name="Work in the UK",
        topic_slug="work-visas",
        category_path=["work-visas"],
        section_path=[chunk_id],
        section_title=chunk_id,
        content=content,
        score=1.0,
    )


def test_default_rag_top_k_is_ten():
    request = RAGQueryRequest(question="What documents do I need?")

    assert request.top_k == 10


def test_route_support_flags_priority_service_as_adjacent_for_skilled_worker_ilr():
    matcher = RouteEvidenceMatcher()
    evidence = [
        Citation(
            source_id="priority-1",
            title="Get a faster decision on your visa or settlement application",
            url="https://www.gov.uk/faster-decision-visa-settlement",
            section_title="Priority service",
            snippet="You will usually get a decision within 5 working days.",
            score=0.9,
        )
    ]

    assert matcher.supports_route(
        category="settle-in-the-uk",
        question="When can a Skilled Worker apply for indefinite leave to remain?",
        evidence=evidence,
    ) is False
    assert matcher.has_adjacent_only(
        category="settle-in-the-uk",
        question="When can a Skilled Worker apply for indefinite leave to remain?",
        evidence=evidence,
    ) is True


def test_route_support_flags_seasonal_worker_as_adjacent_for_skilled_worker_documents():
    matcher = RouteEvidenceMatcher()
    evidence = [
        Citation(
            source_id="seasonal-1",
            title="Seasonal Worker visa (Temporary Work)",
            url="https://www.gov.uk/seasonal-worker-visa",
            section_title="Documents you must provide",
            snippet="Temporary Work Seasonal Worker applicants need documents for horticulture work.",
            score=0.9,
        )
    ]

    assert matcher.supports_route(
        category="work-visas",
        question="What documents do I need for a Skilled Worker visa with a certificate of sponsorship?",
        evidence=evidence,
    ) is False
    assert matcher.has_adjacent_only(
        category="work-visas",
        question="What documents do I need for a Skilled Worker visa with a certificate of sponsorship?",
        evidence=evidence,
    ) is True


def test_route_support_requires_specific_skilled_worker_identity_for_sponsor_answers():
    matcher = RouteEvidenceMatcher()
    evidence = [
        Citation(
            source_id="creative-1",
            title="Creative Worker visa (Temporary Work)",
            url="https://www.gov.uk/creative-worker-visa/eligibility",
            category="work-visas",
            topic_name="Work in the UK",
            topic_slug="work-visas",
            category_path=["Work in the UK", "Creative Worker visa (Temporary Work)"],
            section_path=["Eligibility", "Certificate of sponsorship"],
            section_title="Certificate of sponsorship",
            snippet="You need a certificate of sponsorship reference number before you can apply.",
            score=0.9,
        )
    ]

    assert matcher.supports_route(
        category="work-visas",
        question="Do I need a licensed sponsor for a Skilled Worker visa?",
        evidence=evidence,
        route_id="skilled-worker-visa",
    ) is False
    assert matcher.has_adjacent_only(
        category="work-visas",
        question="Do I need a licensed sponsor for a Skilled Worker visa?",
        evidence=evidence,
        route_id="skilled-worker-visa",
    ) is True


def test_route_support_accepts_standard_visitor_study_evidence():
    matcher = RouteEvidenceMatcher()
    evidence = [
        Citation(
            source_id="visitor-1",
            title="Standard Visitor visa",
            url="https://www.gov.uk/standard-visitor",
            section_title="Visit to study",
            snippet="You can visit the UK to study a recreational course for up to 30 days.",
            score=0.9,
        )
    ]

    assert matcher.supports_route(
        category="tourist-short-stay-visas",
        question="Can I study a recreational course on a Standard Visitor visa?",
        evidence=evidence,
    ) is True


def test_route_support_rejects_paid_engagement_for_standard_visitor_holiday():
    matcher = RouteEvidenceMatcher()
    evidence = [
        Citation(
            source_id="paid-engagement-1",
            title="Visit the UK as a Standard Visitor Visit for a paid engagement or event",
            url="https://www.gov.uk/standard-visitor/paid-engagement-event",
            category="tourist-short-stay-visas",
            topic_name="Visit the UK",
            topic_slug="tourist-short-stay-visas",
            category_path=["Visit the UK"],
            section_path=["Lecturers"],
            section_title="Lecturers",
            snippet="You can be paid to give a lecture or series of lectures about your area of expertise.",
            score=0.9,
        )
    ]

    question = "I want to visit the UK for a holiday and maybe see friends. Is the Standard Visitor route the right place to start?"

    assert matcher.supports_route(
        category="tourist-short-stay-visas",
        question=question,
        evidence=evidence,
        route_id="standard-visitor",
    ) is False
    assert matcher.has_adjacent_only(
        category="tourist-short-stay-visas",
        question=question,
        evidence=evidence,
        route_id="standard-visitor",
    ) is True


def test_route_support_rejects_generic_share_code_for_right_to_rent():
    matcher = RouteEvidenceMatcher()
    evidence = [
        Citation(
            source_id="vignette-1",
            title="Transfer your visa from your passport or replace your visa",
            url="https://www.gov.uk/transfer-visa",
            section_title="If your vignette is in your passport or travel document",
            snippet="You can use a share code to prove your immigration status.",
            score=0.9,
        )
    ]

    assert matcher.supports_route(
        category="what-you-need-to-do",
        question="How can I prove my right to rent to a landlord in England?",
        evidence=evidence,
    ) is False


def test_rag_service_exports_hybrid_retrieval_trace():
    result = _retrieval_result_with_content(
        "student",
        "https://www.gov.uk/student-visa",
        title="Student visa",
        content="You can apply for a Student visa if you are 16 or over.",
    )
    service = RAGService.__new__(RAGService)
    service.retrieval_service = SimpleNamespace(
        search_with_trace=_async_value(
            SimpleNamespace(
                results=[result],
                trace={
                    "reranked_candidates": [
                        {
                            "chunk_id": result.chunk_id,
                            "title": result.title,
                            "url": result.url,
                            "content": result.content,
                        }
                    ],
                    "selected_candidate_ids": [result.chunk_id],
                },
            )
        )
    )
    service.evidence_guard = SimpleNamespace(filter=lambda question, results: SimpleNamespace(results=results, hint=None))
    service.evidence_selector = SimpleNamespace(select=lambda question, results: results)
    service.citation_builder = SimpleNamespace(build=lambda results: [])
    service.grounding_advisor = SimpleNamespace(build_hint=lambda question, results: None)
    service.route_hint_resolver = SimpleNamespace(resolve=lambda question: SimpleNamespace(category=None, namespace=None))
    service.namespace_registry = SimpleNamespace(primary=lambda route_namespace, category_namespace: None)
    service.llm_service = SimpleNamespace(generate=_async_value("Use the GOV.UK Student visa guidance."))

    response = asyncio.run(service.query(db=SimpleNamespace(), question="Can I apply for a Student visa?", top_k=10))

    assert response.agent_state.retrieval_trace[0]["retrieval_type"] == "hybrid_rerank"
    assert response.agent_state.retrieval_trace[0]["trace"]["selected_candidate_ids"] == [result.chunk_id]


def _async_value(value):
    async def inner(*args, **kwargs):
        return value

    return inner
