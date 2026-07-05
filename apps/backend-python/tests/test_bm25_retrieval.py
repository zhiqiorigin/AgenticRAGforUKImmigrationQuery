from types import SimpleNamespace

from app.core.retrieval.bm25 import BM25Document, BM25Scorer, tokenize
from app.core.retrieval.query_expansion import expand_retrieval_query
from app.core.retrieval.pipeline import RetrievalEvidenceSelector
from app.core.retrieval.reranker import RetrievalReranker
from app.core.retrieval.service import RetrievalResult, RetrievalService


def test_tokenize_removes_common_stopwords():
    assert tokenize("What documents do I need for a Skilled Worker visa?") == [
        "documents",
        "skilled",
        "worker",
    ]


def test_bm25_scores_exact_policy_terms_higher():
    scorer = BM25Scorer()

    scores = scorer.score(
        query="certificate of sponsorship skilled worker",
        documents=[
            BM25Document(id="skilled", text="Skilled Worker visa certificate of sponsorship documents"),
            BM25Document(id="visitor", text="Standard Visitor visa tourism and permitted activities"),
        ],
    )

    assert scores["skilled"] > scores["visitor"]


def test_hybrid_reranker_uses_bm25_rank_as_signal():
    reranker = RetrievalReranker()

    lexical_match = reranker.score(
        query="certificate of sponsorship skilled worker",
        title="Documents you must provide",
        distance=0.25,
        vector_rank=5,
        bm25_rank=1,
        bm25_score=6.0,
        topic_name="Work in the UK",
        section_title="Documents you must provide",
        category_path=["Work in the UK", "Skilled Worker visa"],
    )
    lexical_miss = reranker.score(
        query="certificate of sponsorship skilled worker",
        title="Documents you must provide",
        distance=0.25,
        vector_rank=5,
        bm25_rank=20,
        bm25_score=0.0,
        topic_name="Work in the UK",
        section_title="Documents you must provide",
        category_path=["Work in the UK", "Skilled Worker visa"],
    )

    assert lexical_match > lexical_miss


def test_hybrid_reranker_can_score_lexical_only_candidate():
    reranker = RetrievalReranker()

    lexical_only = reranker.score(
        query="appeal deadline decision letter",
        title="Appeal against a visa or immigration decision",
        distance=None,
        vector_rank=None,
        bm25_rank=1,
        bm25_score=8.0,
        topic_name="Immigration appeals and status problems",
        section_title="If you are outside the UK",
        category_path=["Immigration appeals and status problems"],
        section_path=["Appeal against a visa or immigration decision", "Decision letter"],
    )
    weak_vector = reranker.score(
        query="appeal deadline decision letter",
        title="Standard Visitor visa",
        distance=0.7,
        vector_rank=1,
        bm25_rank=20,
        bm25_score=0.0,
        topic_name="Visit the UK",
        section_title="Overview",
        category_path=["Visit the UK"],
        section_path=["Standard Visitor visa", "Overview"],
    )

    assert lexical_only > weak_vector


def test_reranker_uses_passage_content_as_query_document_signal():
    reranker = RetrievalReranker()

    relevant_content = reranker.score(
        query="certificate of sponsorship skilled worker documents",
        title="Documents you must provide",
        distance=0.4,
        vector_rank=10,
        bm25_rank=10,
        bm25_score=2.0,
        topic_name="Work in the UK",
        section_title="Documents you must provide",
        category_path=["Work in the UK", "Skilled Worker visa"],
        section_path=["Skilled Worker visa", "Documents you must provide"],
        content="You need a certificate of sponsorship reference number for a Skilled Worker visa.",
    )
    generic_content = reranker.score(
        query="certificate of sponsorship skilled worker documents",
        title="Documents you must provide",
        distance=0.4,
        vector_rank=10,
        bm25_rank=10,
        bm25_score=2.0,
        topic_name="Work in the UK",
        section_title="Documents you must provide",
        category_path=["Work in the UK", "Skilled Worker visa"],
        section_path=["Skilled Worker visa", "Documents you must provide"],
        content="You must provide documents before you apply online.",
    )

    assert relevant_content > generic_content


def test_lexical_candidate_rows_are_ranked_before_merge():
    service = RetrievalService.__new__(RetrievalService)
    service.bm25 = BM25Scorer()
    weak = _row(
        "weak",
        title="Skilled Worker visa",
        section_title="Overview",
        content="You can apply online.",
    )
    strong = _row(
        "strong",
        title="Skilled Worker visa",
        section_title="Documents you must provide",
        content="You need a certificate of sponsorship reference number. The certificate of sponsorship is required.",
    )

    ranked = service._rank_lexical_candidate_rows(
        query="certificate of sponsorship skilled worker",
        rows=[weak, strong],
        limit=1,
    )

    assert [row.id for row in ranked] == ["strong"]


def test_query_expansion_adds_route_specific_govuk_terms():
    expanded = expand_retrieval_query("Can I still make a late application to the EU Settlement Scheme?")

    assert "EU Settlement Scheme" in expanded
    assert "late application deadline reasonable grounds" in expanded


def test_query_expansion_adds_skilled_worker_ilr_terms():
    expanded = expand_retrieval_query("When can a Skilled Worker apply for ILR?")

    assert "indefinite leave to remain if you have a Skilled Worker visa" in expanded
    assert "continuous residence 5 years" in expanded
    assert "not priority service" in expanded


def test_query_expansion_adds_short_failure_route_terms():
    assert "passport identity documents" in expand_retrieval_query("What documents do I show at border control?")
    assert "At border control" in expand_retrieval_query("What documents do I show at border control?")
    assert "claim asylum in the UK" in expand_retrieval_query("How do I claim asylum in the UK?")
    assert "right to rent in England" in expand_retrieval_query("How do I prove my right to rent?")
    assert "Prove your right to rent in England GOV.UK" in expand_retrieval_query("How do I prove my right to rent?")
    assert "administrative review" in expand_retrieval_query("Can I ask for an administrative review?")
    assert "British National Overseas visa" in expand_retrieval_query("Am I eligible for a BNO visa from Hong Kong?")
    assert "Homes for Ukraine scheme eligibility" in expand_retrieval_query(
        "Can a Ukrainian national apply under Homes for Ukraine?"
    )
    assert "Apply for a visa under the Ukraine Sponsorship Scheme" in expand_retrieval_query(
        "Can a Ukrainian national apply under Homes for Ukraine?"
    )
    assert "as soon as unsafe to return" in expand_retrieval_query("How do I claim asylum in the UK?")


def test_query_expansion_adds_remaining_route_aware_terms():
    assert "immigration health surcharge IHS" in expand_retrieval_query("How much is the IHS?")
    assert "dependants partner child visa" in expand_retrieval_query("Can I bring my child as a dependant?")
    assert "priority service super priority" in expand_retrieval_query("Can I pay for a priority service?")
    assert "Graduate route cannot apply from outside" in expand_retrieval_query(
        "Can I apply for the Graduate visa outside the UK?"
    )
    assert "Skilled Worker visa salary threshold" in expand_retrieval_query(
        "What is the Skilled Worker salary threshold?"
    )
    assert "UK family visa fees" in expand_retrieval_query("How much does a family visa cost?")
    assert "family visa fiance" in expand_retrieval_query("Can my fiance apply for a family visa?")
    assert "right of abode" in expand_retrieval_query("Do Commonwealth citizens have right of abode?")
    assert "Global Talent visa" in expand_retrieval_query("Can I apply for Global Talent without a sponsor?")
    assert "refugee family reunion" in expand_retrieval_query("Can a refugee apply for family reunion?")
    assert "Ukraine Permission Extension" in expand_retrieval_query("Can I apply for Ukraine Permission Extension?")


def test_reranker_boosts_ilr_and_appeal_intent_sections():
    reranker = RetrievalReranker()

    ilr_score = reranker.score(
        query="When can a Skilled Worker apply for ILR?",
        title="Indefinite leave to remain if you have a Skilled Worker visa",
        distance=0.4,
        topic_name="Live permanently in the UK",
        section_title="Eligibility",
        category_path=["Live permanently in the UK"],
        section_path=["Indefinite leave to remain", "Eligibility"],
    )
    work_score = reranker.score(
        query="When can a Skilled Worker apply for ILR?",
        title="Skilled Worker visa",
        distance=0.4,
        topic_name="Work in the UK",
        section_title="Eligibility",
        category_path=["Work in the UK", "Skilled Worker visa"],
        section_path=["Skilled Worker visa", "Eligibility"],
    )

    assert ilr_score > work_score


def test_reranker_prefers_eu_settlement_scheme_over_generic_settlement_service():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("Can I still make a late application to the EU Settlement Scheme?")

    euss_score = reranker.score(
        query=query,
        title="Apply to the EU Settlement Scheme (settled and pre-settled status)",
        distance=0.45,
        topic_name="EU, EEA and Swiss citizens",
        section_title="Who can apply",
        category_path=["EU, EEA and Swiss citizens"],
        section_path=["Apply to the EU Settlement Scheme", "Who can apply"],
    )
    generic_settlement_score = reranker.score(
        query=query,
        title="Get a faster decision on your visa or settlement application",
        distance=0.45,
        topic_name="Live permanently in the UK",
        section_title="Eligible visas when applying from inside the UK",
        category_path=["Live permanently in the UK"],
        section_path=["Get a faster decision on your visa or settlement application"],
    )

    assert euss_score > generic_settlement_score


def test_reranker_prefers_skilled_worker_ilr_over_eu_settlement_scheme():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("When can a Skilled Worker apply for ILR?")

    skilled_worker_ilr_score = reranker.score(
        query=query,
        title="Indefinite leave to remain if you have a Skilled Worker visa",
        distance=0.4,
        topic_name="Live permanently in the UK",
        section_title="Eligibility",
        category_path=["Live permanently in the UK"],
        section_path=["Indefinite leave to remain if you have a Skilled Worker visa", "Eligibility"],
    )
    euss_score = reranker.score(
        query=query,
        title="Apply to the EU Settlement Scheme (settled and pre-settled status)",
        distance=0.4,
        topic_name="EU, EEA and Swiss citizens",
        section_title="What you will get",
        category_path=["EU, EEA and Swiss citizens"],
        section_path=["Apply to the EU Settlement Scheme", "Settled status"],
    )

    assert skilled_worker_ilr_score > euss_score


def test_reranker_suppresses_priority_service_for_skilled_worker_ilr_query():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("When can a Skilled Worker apply for indefinite leave to remain?")

    ilr_score = reranker.score(
        query=query,
        title="Indefinite leave to remain if you have a Skilled Worker visa",
        distance=0.45,
        topic_name="Live permanently in the UK",
        section_title="Eligibility",
        category_path=["Live permanently in the UK"],
        section_path=[
            "Indefinite leave to remain if you have a Skilled Worker visa",
            "Eligibility",
            "5 years",
        ],
    )
    priority_score = reranker.score(
        query=query,
        title="Get a faster decision on your visa or settlement application",
        distance=0.45,
        topic_name="What you need to do",
        section_title="Eligible visas when applying from inside the UK",
        category_path=["What you need to do"],
        section_path=["Get a faster decision on your visa or settlement application", "Priority service"],
    )

    assert ilr_score > priority_score


def test_reranker_prefers_homes_for_ukraine_scheme_for_ukraine_query():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("Can a Ukrainian national apply to come to the UK under Homes for Ukraine?")

    homes_score = reranker.score(
        query=query,
        title="Apply to the Homes for Ukraine Sponsorship Scheme",
        distance=0.48,
        topic_name="Ukrainians and their families",
        section_title="Eligibility",
        category_path=["Ukrainians and their families"],
        section_path=["Homes for Ukraine", "Eligibility"],
    )
    generic_score = reranker.score(
        query=query,
        title="UK visa support for Ukrainian nationals",
        distance=0.48,
        topic_name="Ukrainians and their families",
        section_title="Overview",
        category_path=["Ukrainians and their families"],
        section_path=["Ukraine schemes", "Overview"],
    )

    assert homes_score > generic_score


def test_reranker_prefers_exact_ukraine_sponsorship_page_over_family_permit():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("Can a Ukrainian national apply to come to the UK under Homes for Ukraine?")

    sponsorship_score = reranker.score(
        query=query,
        title="Apply for a visa under the Ukraine Sponsorship Scheme",
        distance=0.55,
        topic_name="Ukrainians and their families",
        section_title="Homes for Ukraine Sponsorship Scheme",
        category_path=["Ukrainians and their families"],
        section_path=["Apply for a visa under the Ukraine Sponsorship Scheme"],
    )
    family_permit_score = reranker.score(
        query=query,
        title="Apply for an EU Settlement Scheme family permit to join family in the UK",
        distance=0.35,
        topic_name="EU, EEA and Swiss citizens",
        section_title="If you're coming to the UK from Ukraine",
        category_path=["EU, EEA and Swiss citizens"],
        section_path=["EU Settlement Scheme family permit", "Ukraine"],
    )

    assert sponsorship_score > family_permit_score


def test_reranker_suppresses_work_sponsorship_noise_for_homes_for_ukraine_query():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("Can a Ukrainian national apply to come to the UK under Homes for Ukraine?")

    homes_score = reranker.score(
        query=query,
        title="Apply for a visa under the Ukraine Sponsorship Scheme",
        distance=0.55,
        topic_name="Ukrainians and their families",
        section_title="Homes for Ukraine Sponsorship Scheme",
        category_path=["Ukrainians and their families"],
        section_path=["Apply for a visa under the Ukraine Sponsorship Scheme", "Eligibility"],
    )
    work_sponsor_score = reranker.score(
        query=query,
        title="International Agreement visa (Temporary Work)",
        distance=0.25,
        topic_name="Work in the UK",
        section_title="Sponsorship",
        category_path=["Work in the UK"],
        section_path=["International Agreement visa", "Sponsorship"],
    )

    assert homes_score > work_sponsor_score


def test_reranker_prefers_appeal_page_over_reconsideration_request():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("How long do I have to appeal a visa refusal decision letter?")

    appeal_score = reranker.score(
        query=query,
        title="Appeal against a visa or immigration decision",
        distance=0.45,
        topic_name="Immigration appeals and status problems",
        section_title="If you are outside the UK",
        category_path=["Immigration appeals and status problems"],
        section_path=["Appeal against a visa or immigration decision", "Decision letter"],
    )
    reconsideration_score = reranker.score(
        query=query,
        title="Ask for a visa administrative review or reconsideration request",
        distance=0.45,
        topic_name="Immigration appeals and status problems",
        section_title="Reconsideration requests",
        category_path=["Immigration appeals and status problems"],
        section_path=["Reconsideration requests"],
    )

    assert appeal_score > reconsideration_score


def test_reranker_penalizes_negated_student_route_for_visitor_study_query():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("Can I take a short recreational course without applying for a Student visa?")

    visitor_study_score = reranker.score(
        query=query,
        title="Standard Visitor visa",
        distance=0.42,
        topic_name="Visit the UK",
        section_title="Visit to study",
        category_path=["Visit the UK"],
        section_path=["Standard Visitor visa", "Visit to study"],
    )
    student_score = reranker.score(
        query=query,
        title="Student visa",
        distance=0.42,
        topic_name="Study in the UK",
        section_title="Eligibility",
        category_path=["Study in the UK"],
        section_path=["Student visa", "Eligibility"],
    )

    assert visitor_study_score > student_score


def test_reranker_prefers_right_to_rent_guidance_for_right_to_rent_query():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("How do I prove my right to rent?")

    right_to_rent_score = reranker.score(
        query=query,
        title="Prove your right to rent in England",
        distance=0.45,
        topic_name="What you need to do",
        section_title="Get a share code",
        category_path=["What you need to do"],
        section_path=["Prove your right to rent in England", "Share code"],
    )
    generic_visa_score = reranker.score(
        query=query,
        title="Check if you need a UK visa",
        distance=0.45,
        topic_name="What you need to do",
        section_title="Overview",
        category_path=["What you need to do"],
        section_path=["Check if you need a UK visa"],
    )

    assert right_to_rent_score > generic_visa_score


def test_reranker_prefers_right_to_rent_page_over_generic_share_code_checker():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("How can I prove my right to rent to a landlord in England?")

    right_to_rent_score = reranker.score(
        query=query,
        title="Prove your right to rent in England",
        distance=0.55,
        topic_name="What you need to do",
        section_title="Get a share code",
        category_path=["What you need to do"],
        section_path=["Prove your right to rent in England", "Share code"],
    )
    generic_checker_score = reranker.score(
        query=query,
        title="Check someone's immigration status: use their share code",
        distance=0.35,
        topic_name="What you need to do",
        section_title="Use a share code",
        category_path=["What you need to do"],
        section_path=["Check someone's immigration status"],
    )

    assert right_to_rent_score > generic_checker_score


def test_reranker_prefers_border_control_guidance_for_arrival_documents_query():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("What documents do I show at border control?")

    border_score = reranker.score(
        query=query,
        title="Entering the UK",
        distance=0.5,
        topic_name="Travelling to the UK",
        section_title="At border control",
        category_path=["Travelling to the UK"],
        section_path=["Entering the UK", "Border control"],
    )
    visitor_score = reranker.score(
        query=query,
        title="Standard Visitor visa",
        distance=0.5,
        topic_name="Visit the UK",
        section_title="Documents you must provide",
        category_path=["Visit the UK"],
        section_path=["Standard Visitor visa", "Documents"],
    )

    assert border_score > visitor_score


def test_reranker_prefers_asylum_guidance_for_claim_asylum_query():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("How do I claim asylum in the UK?")

    asylum_score = reranker.score(
        query=query,
        title="Claim asylum in the UK",
        distance=0.45,
        topic_name="Seek protection or asylum",
        section_title="Apply",
        category_path=["Seek protection or asylum"],
        section_path=["Claim asylum", "Apply"],
    )
    refugee_score = reranker.score(
        query=query,
        title="Family reunion: refugees and asylum",
        distance=0.45,
        topic_name="Family in the UK",
        section_title="Overview",
        category_path=["Family in the UK"],
        section_path=["Family reunion"],
    )

    assert asylum_score > refugee_score


def test_reranker_prefers_asylum_claim_start_over_cancel_or_decision_pages():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("How do I claim asylum in the UK?")

    apply_score = reranker.score(
        query=query,
        title="Claim asylum in the UK",
        distance=0.5,
        topic_name="Seek protection or asylum",
        section_title="Apply",
        category_path=["Seek protection or asylum"],
        section_path=["Claim asylum in the UK", "Apply"],
    )
    cancel_score = reranker.score(
        query=query,
        title="Claim asylum in the UK After your screening",
        distance=0.35,
        topic_name="Seek protection or asylum",
        section_title="Cancel your asylum claim",
        category_path=["Seek protection or asylum"],
        section_path=["Claim asylum in the UK", "After your screening", "Cancel your asylum claim"],
    )

    assert apply_score > cancel_score


def test_reranker_prefers_dependant_guidance_for_child_dependant_query():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("Can I bring my child as a Student dependant?")

    dependant_score = reranker.score(
        query=query,
        title="Student visa",
        distance=0.45,
        topic_name="Study in the UK",
        section_title="Your partner and children",
        category_path=["Study in the UK"],
        section_path=["Student visa", "Your partner and children"],
    )
    generic_student_score = reranker.score(
        query=query,
        title="Student visa",
        distance=0.45,
        topic_name="Study in the UK",
        section_title="Overview",
        category_path=["Study in the UK"],
        section_path=["Student visa", "Overview"],
    )

    assert dependant_score > generic_student_score


def test_reranker_prefers_salary_guidance_for_skilled_worker_salary_query():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("What is the Skilled Worker salary threshold?")

    salary_score = reranker.score(
        query=query,
        title="Skilled Worker visa",
        distance=0.45,
        topic_name="Work in the UK",
        section_title="How much you must be paid",
        category_path=["Work in the UK", "Skilled Worker visa"],
        section_path=["Skilled Worker visa", "Salary", "Going rate"],
    )
    generic_work_score = reranker.score(
        query=query,
        title="Skilled Worker visa",
        distance=0.45,
        topic_name="Work in the UK",
        section_title="Overview",
        category_path=["Work in the UK", "Skilled Worker visa"],
        section_path=["Skilled Worker visa", "Overview"],
    )

    assert salary_score > generic_work_score


def test_reranker_prefers_priority_service_guidance_for_faster_decision_query():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("Can I pay for a priority service for a faster decision?")

    priority_score = reranker.score(
        query=query,
        title="Get a faster decision on your visa or settlement application",
        distance=0.45,
        topic_name="What you need to do",
        section_title="Priority and super priority services",
        category_path=["What you need to do"],
        section_path=["Get a faster decision", "Priority service"],
    )
    fee_score = reranker.score(
        query=query,
        title="Home Office immigration and nationality fees",
        distance=0.45,
        topic_name="What you need to do",
        section_title="Fee table",
        category_path=["What you need to do"],
        section_path=["Fees"],
    )

    assert priority_score > fee_score


def test_reranker_prefers_global_talent_over_skilled_worker_sponsor_noise():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("Can I apply for Global Talent without a sponsor?")

    global_talent_score = reranker.score(
        query=query,
        title="Global Talent visa",
        distance=0.55,
        topic_name="Work in the UK",
        section_title="Eligibility",
        category_path=["Work in the UK"],
        section_path=["Global Talent visa", "Eligibility", "Endorsement"],
    )
    skilled_worker_score = reranker.score(
        query=query,
        title="Skilled Worker visa",
        distance=0.35,
        topic_name="Work in the UK",
        section_title="Certificate of sponsorship",
        category_path=["Work in the UK"],
        section_path=["Skilled Worker visa", "Certificate of sponsorship"],
    )

    assert global_talent_score > skilled_worker_score


def test_reranker_prefers_ukraine_permission_extension_over_sponsorship_scheme():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("Can I apply for Ukraine Permission Extension?")

    extension_score = reranker.score(
        query=query,
        title="Ukraine Permission Extension scheme",
        distance=0.55,
        topic_name="Ukrainians and their families",
        section_title="Eligibility",
        category_path=["Ukrainians and their families"],
        section_path=["Ukraine Permission Extension", "Eligibility"],
    )
    sponsorship_score = reranker.score(
        query=query,
        title="Apply for a visa under the Ukraine Sponsorship Scheme",
        distance=0.35,
        topic_name="Ukrainians and their families",
        section_title="Homes for Ukraine Sponsorship Scheme",
        category_path=["Ukrainians and their families"],
        section_path=["Apply for a visa under the Ukraine Sponsorship Scheme"],
    )

    assert extension_score > sponsorship_score


def test_reranker_prefers_right_of_abode_over_bno_visa_noise():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("Do Commonwealth citizens have right of abode in the UK?")

    abode_score = reranker.score(
        query=query,
        title="Right of abode",
        distance=0.55,
        topic_name="Commonwealth citizens and British nationals overseas",
        section_title="Eligibility",
        category_path=["Commonwealth citizens and British nationals overseas"],
        section_path=["Right of abode", "Certificate of entitlement"],
    )
    bno_score = reranker.score(
        query=query,
        title="British National (Overseas) visa",
        distance=0.35,
        topic_name="Commonwealth citizens and British nationals overseas",
        section_title="Who can apply",
        category_path=["Commonwealth citizens and British nationals overseas"],
        section_path=["British National (Overseas) visa", "Who can apply"],
    )

    assert abode_score > bno_score


def test_reranker_prefers_ihs_cost_over_refund_context():
    reranker = RetrievalReranker()
    query = expand_retrieval_query("How much is the IHS for a Student visa?")

    cost_score = reranker.score(
        query=query,
        title="Pay for UK healthcare as part of your immigration application",
        distance=0.5,
        topic_name="What you need to do",
        section_title="How much you have to pay",
        category_path=["What you need to do"],
        section_path=["Immigration health surcharge", "How much you have to pay"],
    )
    refund_score = reranker.score(
        query=query,
        title="Pay for UK healthcare as part of your immigration application",
        distance=0.35,
        topic_name="What you need to do",
        section_title="Refunds",
        category_path=["What you need to do"],
        section_path=["Immigration health surcharge", "Refunds"],
    )

    assert cost_score > refund_score


def test_retrieval_service_boosts_skilled_worker_visitor_switch_restriction():
    service = RetrievalService.__new__(RetrievalService)
    query = expand_retrieval_query(
        "Can I switch from a Standard Visitor visa to a Skilled Worker visa inside the UK?"
    )

    restriction_boost = service._constraint_boost(
        query=query,
        title="Skilled Worker visa",
        url="https://www.gov.uk/skilled-worker-visa/switch-to-this-visa",
        section_title="Who cannot apply to switch to this visa",
        content="You cannot apply to switch to this visa if you are currently in the UK on a visit visa.",
    )
    generic_switch_boost = service._constraint_boost(
        query=query,
        title="Skilled Worker visa",
        url="https://www.gov.uk/skilled-worker-visa/switch-to-this-visa",
        section_title="Apply to switch to a Skilled Worker visa",
        content="You must apply online before your current visa expires.",
    )

    assert restriction_boost > generic_switch_boost


def test_retrieval_service_boosts_border_control_over_evisa_noise():
    service = RetrievalService.__new__(RetrievalService)
    query = expand_retrieval_query("Who can use eGates when arriving in the UK?")

    border_boost = service._constraint_boost(
        query=query,
        title="UK border control",
        url="https://www.gov.uk/uk-border-control/at-border-control",
        section_title="At border control",
        content="You may be able to use eGates at border control if you have an eligible passport.",
    )
    evisa_boost = service._constraint_boost(
        query=query,
        title="eVisas: access and use your online immigration status",
        url="https://www.gov.uk/evisa/travel-with-evisa",
        section_title="If you have a biometric passport",
        content="You can update your passport details when you are outside the UK.",
    )

    assert border_boost > evisa_boost


def test_evidence_selector_prefers_ihs_cost_over_refund_slot():
    selector = RetrievalEvidenceSelector()
    refund = RetrievalResult(
        chunk_id="refund",
        document_id="health",
        title="Pay for UK healthcare as part of your immigration application",
        url="https://www.gov.uk/healthcare-immigration-application/refunds",
        category="what-you-need-to-do",
        topic_name="What you need to do",
        topic_slug="what-you-need-to-do",
        category_path=["What you need to do"],
        section_path=["Immigration health surcharge", "Refunds"],
        section_title="Refunds",
        content="You may get a refund if your application is refused.",
        score=1.2,
    )
    cost = RetrievalResult(
        chunk_id="cost",
        document_id="health",
        title="Pay for UK healthcare as part of your immigration application",
        url="https://www.gov.uk/healthcare-immigration-application/how-much-pay",
        category="what-you-need-to-do",
        topic_name="What you need to do",
        topic_slug="what-you-need-to-do",
        category_path=["What you need to do"],
        section_path=["Immigration health surcharge", "How much you have to pay"],
        section_title="How much you have to pay",
        content="Students pay the immigration health surcharge per year of permission.",
        score=0.8,
    )

    selected = selector.select(
        question="How much is the immigration health surcharge for a Student visa?",
        results=[refund, cost],
        limit=1,
        route_id="healthcare-immigration-application",
    )

    assert [item.chunk_id for item in selected] == ["cost"]


def test_reranker_generic_penalty_suppresses_route_mismatch():
    reranker = RetrievalReranker()

    graduate_score = reranker.score(
        query="Can I apply for the Graduate visa outside the UK?",
        title="Graduate visa",
        distance=0.45,
        topic_name="Study in the UK",
        section_title="Apply",
        category_path=["Study in the UK"],
        section_path=["Graduate visa", "Apply"],
    )
    student_score = reranker.score(
        query="Can I apply for the Graduate visa outside the UK?",
        title="Student visa",
        distance=0.35,
        topic_name="Study in the UK",
        section_title="Eligibility",
        category_path=["Study in the UK"],
        section_path=["Student visa", "Eligibility"],
    )

    assert graduate_score > student_score


def _row(id_: str, *, title: str, section_title: str, content: str):
    return SimpleNamespace(
        id=id_,
        title=title,
        category="work-visas",
        metadata_json={
            "topic_name": "Work in the UK",
            "category_path": ["Work in the UK", "Skilled Worker visa"],
            "section_path": ["Skilled Worker visa", section_title],
        },
        section_title=section_title,
        content=content,
    )


def test_reranker_generic_penalty_suppresses_intent_mismatch():
    reranker = RetrievalReranker()

    document_score = reranker.score(
        query="What documents do I need for a family visa?",
        title="Family visas: apply, extend or switch",
        distance=0.45,
        topic_name="Family in the UK",
        section_title="Documents you need to provide",
        category_path=["Family in the UK"],
        section_path=["Family visas", "Documents you need to provide"],
    )
    fee_score = reranker.score(
        query="What documents do I need for a family visa?",
        title="Family visas: apply, extend or switch",
        distance=0.35,
        topic_name="Family in the UK",
        section_title="Fees",
        category_path=["Family in the UK"],
        section_path=["Family visas", "Fees"],
    )

    assert document_score > fee_score
