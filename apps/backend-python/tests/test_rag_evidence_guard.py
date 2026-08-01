from app.core.rag.evidence_guard import RAGEvidenceGuard
from app.core.retrieval.service import RetrievalResult


def result(
    *,
    title: str,
    content: str,
    section_title: str | None = None,
    topic_name: str | None = None,
    category_path: list[str] | None = None,
    section_path: list[str] | None = None,
    url: str = "https://www.gov.uk/example",
    score: float = 0.5,
) -> RetrievalResult:
    return RetrievalResult(
        chunk_id=title.lower().replace(" ", "-"),
        document_id="doc",
        title=title,
        url=url,
        category=None,
        topic_name=topic_name,
        topic_slug=None,
        category_path=category_path or [],
        section_path=section_path or [],
        section_title=section_title,
        content=content,
        score=score,
    )


def test_evidence_guard_prefers_right_to_rent_over_right_to_work():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="How can I prove my right to rent to a landlord in England?",
        results=[
            result(
                title="Prove your right to work to an employer",
                content="You may be able to get a share code. Your employer can check if you can work.",
                section_path=["Prove your right to work"],
                score=0.9,
            ),
            result(
                title="Prove your right to rent in England",
                content="You can get a share code to prove your right to rent to a landlord.",
                section_path=["Prove your right to rent in England", "Share code"],
                score=0.7,
            ),
        ],
    )

    assert [item.title for item in guarded.results] == ["Prove your right to rent in England"]
    assert guarded.hint and "directly support this question" in guarded.hint
    assert "right_to_rent" not in guarded.hint


def test_evidence_guard_rejects_generic_immigration_status_for_right_to_rent():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="How can I prove my right to rent to a landlord in England?",
        results=[
            result(
                title="Check someone's immigration status: use their share code",
                content=(
                    "Use a different service to check someone's right to rent in England. "
                    "This page checks someone else's immigration status."
                ),
                section_path=["Check someone's immigration status"],
                score=0.9,
            ),
            result(
                title="Prove your right to rent in England",
                content="You can get a share code to prove your right to rent to a landlord.",
                section_path=["Prove your right to rent in England", "Share code"],
                score=0.6,
            ),
        ],
    )

    assert [item.title for item in guarded.results] == ["Prove your right to rent in England"]


def test_evidence_guard_does_not_treat_generic_share_code_as_right_to_rent_support():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="How can I prove my right to rent to a landlord in England?",
        results=[
            result(
                title="Transfer your visa from your passport or replace your visa",
                section_title="If your vignette is in your passport or travel document",
                content="You can use a share code to prove your immigration status.",
                score=0.9,
            )
        ],
    )

    assert guarded.results == []
    assert guarded.hint and "does not contain direct support" in guarded.hint


def test_evidence_guard_prefers_claim_asylum_start_over_cancellation_context():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="How do I claim asylum in the UK?",
        results=[
            result(
                title="Claim asylum in the UK After your screening",
                section_title="Cancel your asylum claim",
                content="Email the Home Office if you want to stop your asylum claim.",
                score=0.9,
            ),
            result(
                title="Claim asylum in the UK",
                section_title="Apply",
                content="You should apply when you arrive in the UK or as soon as possible. You register at a screening.",
                score=0.6,
            ),
        ],
    )

    assert [item.section_title for item in guarded.results] == ["Apply"]


def test_evidence_guard_prefers_appeal_decision_letter_over_adviser_pages():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="Can I appeal if my UK visa application was refused?",
        results=[
            result(
                title="Find an immigration adviser",
                content="An immigration adviser can help you fill in forms and represent you at a tribunal.",
                score=0.9,
            ),
            result(
                title="Appeal against a visa or immigration decision",
                content="Your decision letter will tell you if you can apply for an appeal to the tribunal.",
                score=0.7,
            ),
        ],
    )

    assert [item.title for item in guarded.results] == ["Appeal against a visa or immigration decision"]
    assert guarded.hint and "appeal_refusal" not in guarded.hint


def test_evidence_guard_excludes_upper_tribunal_for_initial_visa_refusal():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="Can I appeal if my UK visa application was refused?",
        results=[
            result(
                title="Appeal a decision by the immigration and asylum tribunal",
                section_title="If you're refused permission to appeal",
                content="You can apply to the Upper Tribunal for permission to appeal if the First-tier Tribunal refuses.",
                score=0.9,
            ),
            result(
                title="Appeal against a visa or immigration decision",
                section_title="How long you have to appeal",
                content="The time you have to submit your appeal depends on where you're applying from. Your decision letter will tell you how to appeal.",
                score=0.7,
            ),
        ],
    )

    assert [item.title for item in guarded.results] == ["Appeal against a visa or immigration decision"]


def test_evidence_guard_rejects_creative_worker_for_homes_for_ukraine():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="Can a Ukrainian national apply to come to the UK under Homes for Ukraine?",
        results=[
            result(
                title="Creative Worker visa (Temporary Work)",
                section_title="Certificate of sponsorship",
                content="You need a licensed sponsor to give you a certificate of sponsorship before you can apply.",
                score=0.9,
            ),
            result(
                title="Apply for a visa under the Ukraine Sponsorship Scheme",
                section_title="Eligibility",
                content="Homes for Ukraine lets eligible Ukrainian nationals apply to come to the UK with a sponsor.",
                score=0.7,
            ),
        ],
    )

    assert [item.title for item in guarded.results] == ["Apply for a visa under the Ukraine Sponsorship Scheme"]


def test_evidence_guard_prefers_bno_who_can_apply_over_document_noise():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="Can a Hong Kong British National Overseas citizen apply for the BNO visa?",
        results=[
            result(
                title="British National (Overseas) visa Documents you'll need to apply",
                section_title="When you need a TB test certificate",
                content="If you've been living in Hong Kong, you may need a TB test certificate.",
                score=0.9,
            ),
            result(
                title="British National (Overseas) visa Overview",
                section_title="Who can apply",
                content="You can apply for a BNO visa if you're 18 or older and a British national (overseas). Your permanent home must be in Hong Kong if applying from outside the UK.",
                score=0.7,
            ),
        ],
    )

    assert [item.section_title for item in guarded.results] == ["Who can apply"]


def test_evidence_guard_prefers_skilled_worker_ilr_over_priority_service():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="When can a Skilled Worker apply for indefinite leave to remain?",
        results=[
            result(
                title="Get a faster decision on your visa or settlement application",
                content="Using the priority service means you will usually get a decision within 5 working days.",
                score=0.9,
            ),
            result(
                title="Indefinite leave to remain if you have a Skilled Worker visa",
                content="You can usually apply for indefinite leave to remain after 5 years on a Skilled Worker visa.",
                score=0.7,
            ),
        ],
    )

    assert [item.title for item in guarded.results] == [
        "Indefinite leave to remain if you have a Skilled Worker visa"
    ]


def test_evidence_guard_asks_clarification_for_ambiguous_family_fee():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="How much does a family visa cost?",
        results=[
            result(
                title="Family visas: apply, extend or switch",
                section_title="Fees",
                content="How much it costs depends on who you’re joining and how you apply. Cost if joining your partner, parent or child.",
                score=0.8,
            ),
            result(
                title="Religious Worker visa (Temporary Work)",
                section_title="How much it costs",
                content="You, your partner or children will each need to pay the application fee.",
                score=0.9,
            ),
        ],
    )

    assert [item.title for item in guarded.results] == ["Family visas: apply, extend or switch"]
    assert guarded.hint and "Ask one concise clarification question" in guarded.hint


def test_evidence_guard_prefers_family_partner_fee_row_over_adult_relative_fee():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="I want to join my spouse from outside the UK. How much does a family visa cost?",
        results=[
            result(
                title="Family visas: apply, extend or switch",
                section_title="Cost for adults who need to be looked after by a relative",
                content="Adult who needs to be looked after by a relative. Otherwise it costs £3,635 outside the UK.",
                score=0.9,
            ),
            result(
                title="Family visas: apply, extend or switch",
                section_title="Fees",
                content="Cost if joining your partner, parent or child. Apply outside the UK £2,064. Apply in the UK £1,407.",
                score=0.7,
            ),
        ],
    )

    assert [item.section_title for item in guarded.results] == ["Fees"]


def test_evidence_guard_prefers_skilled_worker_documents_over_seasonal_worker():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="What documents do I need for a Skilled Worker visa with a certificate of sponsorship?",
        results=[
            result(
                title="Seasonal Worker visa",
                section_title="Documents you must provide",
                content="Temporary Work Seasonal Worker applicants need documents for horticulture work.",
                score=0.9,
            ),
            result(
                title="Skilled Worker visa",
                section_title="Documents you must provide",
                content="You must provide your certificate of sponsorship reference number and a valid passport.",
                score=0.7,
            ),
        ],
    )

    assert [item.title for item in guarded.results] == ["Skilled Worker visa"]


def test_evidence_guard_prefers_seasonal_worker_horticulture_over_skilled_worker():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="What can I do on a Seasonal Worker visa for horticulture work?",
        results=[
            result(
                title="Skilled Worker visa",
                section_title="Your job",
                content="You need a certificate of sponsorship and must be paid the going rate.",
                score=0.9,
            ),
            result(
                title="Seasonal Worker visa (Temporary Work)",
                section_title="What you can and cannot do",
                content="You can do horticulture work in the UK on a Seasonal Worker visa.",
                score=0.7,
            ),
        ],
    )

    assert [item.title for item in guarded.results] == ["Seasonal Worker visa (Temporary Work)"]


def test_evidence_guard_prefers_student_documents_over_standard_visitor_study():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question=(
            "I have a CAS for a full-time degree. Which Student visa documents do I need, "
            "not Standard Visitor documents?"
        ),
        results=[
            result(
                title="Standard Visitor visa",
                section_title="Visit to study",
                content="You can visit to study a short course.",
                score=0.9,
            ),
            result(
                title="Student visa",
                section_title="Documents you must provide",
                content="You must provide a current passport and a Confirmation of Acceptance for Studies.",
                score=0.7,
            ),
        ],
    )

    assert [item.title for item in guarded.results] == ["Student visa"]


def test_evidence_guard_prefers_global_talent_over_skilled_worker_sponsor():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="Can I apply for Global Talent without a sponsor?",
        results=[
            result(
                title="Skilled Worker visa",
                section_title="Certificate of sponsorship",
                content="You need a certificate of sponsorship from a licensed sponsor.",
                score=0.9,
            ),
            result(
                title="Global Talent visa",
                section_title="Eligibility",
                content="You can apply for a Global Talent visa with an endorsement for your field.",
                score=0.6,
            ),
        ],
    )

    assert [item.title for item in guarded.results] == ["Global Talent visa"]


def test_evidence_guard_prefers_ukraine_permission_extension_over_homes_for_ukraine():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="Can I apply for Ukraine Permission Extension?",
        results=[
            result(
                title="Apply for a visa under the Ukraine Sponsorship Scheme",
                content="Homes for Ukraine lets eligible Ukrainians apply with a sponsor.",
                score=0.9,
            ),
            result(
                title="Ukraine Permission Extension scheme",
                content="The Ukraine Permission Extension scheme lets eligible Ukrainians apply for permission to stay in the UK.",
                score=0.6,
            ),
        ],
    )

    assert [item.title for item in guarded.results] == ["Ukraine Permission Extension scheme"]


def test_evidence_guard_prefers_right_of_abode_over_bno_noise():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="Do Commonwealth citizens have right of abode in the UK?",
        results=[
            result(
                title="British National (Overseas) visa",
                section_title="Who can apply",
                content="You can apply for a British National Overseas visa if you are from Hong Kong.",
                score=0.9,
            ),
            result(
                title="Right of abode",
                section_title="Eligibility",
                content="You may have right of abode as a Commonwealth citizen and can prove it with a certificate of entitlement.",
                score=0.6,
            ),
        ],
    )

    assert [item.title for item in guarded.results] == ["Right of abode"]


def test_evidence_guard_prefers_ihs_cost_over_refund_context():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="How much is the IHS for a Student visa?",
        results=[
            result(
                title="Pay for UK healthcare as part of your immigration application",
                section_title="Refunds",
                content="You can get an IHS refund after an appeal or administrative review.",
                score=0.9,
            ),
            result(
                title="Pay for UK healthcare as part of your immigration application",
                section_title="How much you have to pay",
                content="You usually pay the immigration health surcharge per year of permission.",
                score=0.6,
            ),
        ],
    )

    assert [item.section_title for item in guarded.results] == ["How much you have to pay"]


def test_evidence_guard_warns_when_no_direct_support_is_available():
    guard = RAGEvidenceGuard()

    guarded = guard.filter(
        question="How can I prove my right to rent to a landlord in England?",
        results=[
            result(
                title="Prove your right to work to an employer",
                content="Your employer can use the employer checking service.",
            )
        ],
    )

    assert guarded.results == []
    assert guarded.hint and "does not contain direct support" in guarded.hint
