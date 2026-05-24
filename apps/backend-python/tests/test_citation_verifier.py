from app.core.verification.citation_verifier import (
    APPROVED,
    NEEDS_CITATION,
    NOT_APPLICABLE,
    UNSUPPORTED,
    CitationVerifier,
)
from app.schemas.citation import Citation


def citation(source_id: str = "rule_1") -> Citation:
    return Citation(
        source_id=source_id,
        title="Family visas: apply, extend or switch",
        url="https://www.gov.uk/government/publications/visa-regulations-revised-table/home-office-immigration-and-nationality-fees-8-april-2026",
        category="family-visas",
        section_title="Fees",
        snippet="Cost if joining your partner, parent or child: GBP 2,064",
        score=1.0,
    )


def test_verifier_approves_supported_fee_rule_answer():
    result = CitationVerifier().verify(
        answer="The fee is GBP 2,064.",
        citations=[citation("family_partner_parent_child_outside_uk")],
        selected_tool="fee_rule",
        matched_rule_id="family_partner_parent_child_outside_uk",
        expected_amount="GBP 2,064",
    )

    assert result.status == APPROVED
    assert result.unsupported_claims == []
    assert "matched fee rule citation attached" in result.checks
    assert "fee amount appears in answer" in result.checks


def test_verifier_rejects_fee_answer_missing_expected_amount():
    result = CitationVerifier().verify(
        answer="The fee is GBP 3,250.",
        citations=[citation("family_partner_parent_child_outside_uk")],
        selected_tool="fee_rule",
        matched_rule_id="family_partner_parent_child_outside_uk",
        expected_amount="GBP 2,064",
    )

    assert result.status == UNSUPPORTED
    assert "fee amount is missing from answer" in result.unsupported_claims


def test_verifier_marks_vector_answer_without_citations_as_needing_citation():
    result = CitationVerifier().verify(
        answer="You may need documents.",
        citations=[],
        selected_tool="vector_retrieval",
    )

    assert result.status == NEEDS_CITATION
    assert result.unsupported_claims == ["answer has no citation support"]


def test_verifier_skips_clarification_response():
    result = CitationVerifier().verify(
        answer="I need more information.",
        citations=[],
        selected_tool="clarification",
    )

    assert result.status == NOT_APPLICABLE
