from app.core.agent.reflection.contracts import CandidateAnswer, EvidencePack
from app.core.agent.reflection.reflection import ReflectionAgent
from app.schemas.citation import Citation


def citation(
    source_id: str = "rule-1",
    *,
    title: str = "GOV.UK fees",
    url: str = "https://www.gov.uk/example",
    category: str | None = None,
    section_title: str | None = None,
    snippet: str = "The fee is GBP 123.",
    score: float = 1.0,
) -> Citation:
    return Citation(
        source_id=source_id,
        title=title,
        url=url,
        category=category,
        section_title=section_title,
        snippet=snippet,
        score=score,
    )


def candidate(
    *,
    question: str = "How much is the fee?",
    selected_tool: str = "vector_retrieval",
    citations: list[Citation] | None = None,
    matched_rule_id: str | None = None,
    missing_evidence: list[str] | None = None,
    answer: str = "The fee is GBP 123.",
) -> CandidateAnswer:
    candidate_citations = citations if citations is not None else [citation()]
    return CandidateAnswer(
        question=question,
        answer=answer,
        citations=candidate_citations,
        selected_tool=selected_tool,
        matched_rule_id=matched_rule_id,
        extracted_facts={},
        evidence_pack=EvidencePack(
            citations=candidate_citations,
            selected_tool=selected_tool,
            matched_rule_id=matched_rule_id,
            evidence_sufficiency="sufficient"
            if candidate_citations or matched_rule_id or selected_tool == "clarification"
            else "insufficient",
            missing_evidence=missing_evidence or [],
        ),
    )


def test_reflection_agent_approves_cited_vector_answer():
    verdict = ReflectionAgent().reflect(candidate())

    assert verdict.decision == "approve"
    assert verdict.checks["citation_supported"] is True
    assert verdict.checks["evidence_sufficient"] is True


def test_reflection_agent_revises_fee_answer_without_matched_rule_citation():
    verdict = ReflectionAgent().reflect(
        candidate(
            selected_tool="fee_rule",
            citations=[citation("different-rule")],
            matched_rule_id="rule-1",
        )
    )

    assert verdict.decision == "revise"
    assert verdict.checks["rule_exact"] is False
    assert "fee answer is not backed" in verdict.unsupported_claims[0]


def test_reflection_agent_asks_clarification_for_clarification_candidate():
    verdict = ReflectionAgent().reflect(
        candidate(
            selected_tool="clarification",
            citations=[],
            missing_evidence=["Are you applying inside or outside the UK?"],
        )
    )

    assert verdict.decision == "ask_clarification"
    assert verdict.checks["missing_facts_resolved"] is False
    assert verdict.clarification_question == "Are you applying inside or outside the UK?"


def test_reflection_agent_refuses_no_evidence_answer():
    verdict = ReflectionAgent().reflect(candidate(citations=[]))

    assert verdict.decision == "refuse_no_evidence"
    assert verdict.checks["evidence_sufficient"] is False
    assert "no sufficient GOV.UK evidence" in verdict.unsupported_claims[0]


def test_reflection_agent_revises_insufficient_evidence_answer_when_citations_exist():
    verdict = ReflectionAgent().reflect(
        candidate(answer="The available GOV.UK evidence is not enough to answer reliably.")
    )

    assert verdict.decision == "revise"
    assert verdict.checks["citation_supported"] is True
    assert verdict.checks["evidence_sufficient"] is True


def test_reflection_agent_revises_cited_answer_not_aligned_with_evidence():
    verdict = ReflectionAgent().reflect(
        candidate(
            answer="You can work full time in the UK immediately.",
            citations=[citation()],
        )
    )

    assert verdict.decision == "revise"
    assert verdict.checks["answer_evidence_aligned"] is False
    assert "does not align" in verdict.unsupported_claims[0]


def test_reflection_agent_refuses_impossible_topic_with_unrelated_evidence():
    unrelated = Citation(
        source_id="settlement-1",
        title="EU Settlement Scheme",
        url="https://www.gov.uk/settled-status-eu-citizens-families",
        category="settle-in-the-uk",
        section_title="Overview",
        snippet="You may be eligible for settled status in the UK.",
        score=0.9,
    )

    verdict = ReflectionAgent().reflect(
        candidate(
            question="What UK visa lets me move to Mars for settlement?",
            answer="There is no UK visa for Mars settlement.",
            citations=[unrelated],
        )
    )

    assert verdict.decision == "refuse_no_evidence"
    assert verdict.checks["question_evidence_topic_mismatch"] is True
    assert "unrelated to the question topic" in verdict.unsupported_claims[0]


def test_reflection_agent_rejects_right_to_work_evidence_for_right_to_rent():
    verdict = ReflectionAgent().reflect(
        candidate(
            question="How can I prove my right to rent to a landlord in England?",
            answer="Use a share code to prove your right to rent.",
            citations=[
                citation(
                    title="Prove your right to work to an employer",
                    category="what-you-need-to-do",
                    section_title="Get a share code",
                    snippet="Your employer can check your right to work using a share code.",
                )
            ],
        )
    )

    assert verdict.decision == "refuse_no_evidence"
    assert verdict.checks["question_evidence_topic_mismatch"] is True


def test_reflection_agent_rejects_priority_service_evidence_for_skilled_worker_ilr():
    verdict = ReflectionAgent().reflect(
        candidate(
            question="When can a Skilled Worker apply for indefinite leave to remain?",
            answer="You can usually apply after 5 years.",
            citations=[
                citation(
                    title="Get a faster decision on your visa or settlement application",
                    section_title="Priority service",
                    snippet="Using the priority service means you will usually get a decision within 5 working days.",
                )
            ],
        )
    )

    assert verdict.decision == "refuse_no_evidence"
    assert verdict.checks["question_evidence_topic_mismatch"] is True


def test_reflection_agent_rejects_seasonal_worker_evidence_for_skilled_worker_documents():
    verdict = ReflectionAgent().reflect(
        candidate(
            question="What documents do I need for a Skilled Worker visa with a certificate of sponsorship?",
            answer="You need a certificate of sponsorship reference number and a passport.",
            citations=[
                citation(
                    title="Seasonal Worker visa (Temporary Work)",
                    section_title="Documents you must provide",
                    snippet="Temporary Work Seasonal Worker applicants need documents for horticulture work.",
                )
            ],
        )
    )

    assert verdict.decision == "refuse_no_evidence"
    assert verdict.checks["question_evidence_topic_mismatch"] is True


def test_reflection_agent_rejects_creative_worker_evidence_for_homes_for_ukraine():
    verdict = ReflectionAgent().reflect(
        candidate(
            question="Can a Ukrainian national apply under Homes for Ukraine?",
            answer="A Ukrainian national can apply with a sponsor.",
            citations=[
                citation(
                    title="Creative Worker visa",
                    section_title="Certificate of sponsorship",
                    snippet="You need a certificate of sponsorship from a licensed sponsor.",
                )
            ],
        )
    )

    assert verdict.decision == "refuse_no_evidence"
    assert verdict.checks["question_evidence_topic_mismatch"] is True


def test_reflection_agent_accepts_student_documents_when_question_excludes_standard_visitor():
    verdict = ReflectionAgent().reflect(
        candidate(
            question="I have a CAS for a full-time degree. Which Student visa documents do I need, not Standard Visitor documents?",
            answer="You need a passport and a Confirmation of Acceptance for Studies.",
            citations=[
                citation(
                    title="Student visa Documents you'll need to apply",
                    section_title="Documents you'll need to apply",
                    snippet="You must provide a current passport and a Confirmation of Acceptance for Studies.",
                )
            ],
        )
    )

    assert verdict.decision == "approve"
    assert verdict.checks["question_evidence_topic_mismatch"] is False
