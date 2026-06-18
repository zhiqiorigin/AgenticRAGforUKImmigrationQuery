from app.core.retrieval.reranker import RetrievalReranker
from app.core.retrieval.route_support import RouteEvidenceMatcher
from app.core.retrieval.service import RetrievalService
from app.evaluation.step1_generate_system_outputs import parse_args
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


def test_retrieval_service_adds_unfiltered_lexical_candidates_when_filter_is_used():
    service = RetrievalService.__new__(RetrievalService)

    assert service._lexical_candidate_categories("work-visas") == ["work-visas", None]
    assert service._lexical_candidate_categories(None) == [None]


def test_default_rag_top_k_is_ten():
    request = RAGQueryRequest(question="What documents do I need?")

    assert request.top_k == 10


def test_step1_default_top_k_follows_system_default(monkeypatch):
    monkeypatch.setattr("sys.argv", ["step1_generate_system_outputs"])

    args = parse_args()

    assert args.top_k == 10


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
