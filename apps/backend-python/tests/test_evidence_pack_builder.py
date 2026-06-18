from app.core.agent.reflection.evidence import EvidencePackBuilder
from app.schemas.citation import Citation


def citation(
    *,
    source_id: str,
    title: str,
    section_title: str,
    snippet: str,
    score: float,
) -> Citation:
    return Citation(
        source_id=source_id,
        title=title,
        url=f"https://www.gov.uk/{source_id}",
        category="work-visas",
        section_title=section_title,
        snippet=snippet,
        score=score,
    )


def test_evidence_pack_prefers_direct_support_over_broad_high_score_source():
    broad = citation(
        source_id="overview",
        title="Skilled Worker visa",
        section_title="Overview",
        snippet="You can come to or stay in the UK to do an eligible job.",
        score=0.95,
    )
    direct = citation(
        source_id="settlement",
        title="Skilled Worker visa",
        section_title="Settlement",
        snippet="You may be able to apply for indefinite leave to remain after living in the UK for 5 years.",
        score=0.72,
    )

    pack = EvidencePackBuilder().from_citations(
        [broad, direct],
        question="When can a Skilled Worker apply for indefinite leave to remain?",
        answer="A Skilled Worker may be able to apply for indefinite leave to remain after 5 years.",
        selected_tool="vector_retrieval",
    )

    assert [item.source_id for item in pack.citations] == ["settlement", "overview"]
    assert pack.retrieved_sources[0]["source_id"] == "settlement"
    assert pack.evidence_sufficiency == "sufficient"


def test_evidence_pack_keeps_low_sufficiency_after_support_sorting():
    weak = citation(
        source_id="weak",
        title="Student visa",
        section_title="Documents",
        snippet="You must provide documents.",
        score=0.05,
    )

    pack = EvidencePackBuilder().from_citations(
        [weak],
        question="What documents do I need for a Student visa?",
        selected_tool="vector_retrieval",
    )

    assert pack.evidence_sufficiency == "low"
