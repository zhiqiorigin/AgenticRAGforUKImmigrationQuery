from app.core.agent.reflection.contracts import CandidateAnswer, EvidencePack
from app.core.agent.reflection.reflection import ReflectionAgent
from app.schemas.citation import Citation


def citation(source_id: str = "rule-1") -> Citation:
    return Citation(
        source_id=source_id,
        title="GOV.UK fees",
        url="https://www.gov.uk/example",
        snippet="The fee is GBP 123.",
        score=1.0,
    )


def candidate(
    *,
    selected_tool: str = "vector_retrieval",
    citations: list[Citation] | None = None,
    matched_rule_id: str | None = None,
    missing_evidence: list[str] | None = None,
) -> CandidateAnswer:
    candidate_citations = citations if citations is not None else [citation()]
    return CandidateAnswer(
        question="How much is the fee?",
        answer="The fee is GBP 123.",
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
