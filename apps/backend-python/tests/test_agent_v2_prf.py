from app.core.agent_v2.policies.pseudo_relevance_feedback import (
    build_prf_query,
    extract_bounded_prf_terms,
)
from app.core.retrieval.service import RetrievalResult


def candidate(*, chunk_id: str, url: str, topic: str, title: str, section: str):
    return RetrievalResult(
        chunk_id=chunk_id,
        document_id=chunk_id,
        title=title,
        url=url,
        category=topic,
        topic_name=topic,
        topic_slug=topic,
        category_path=[topic],
        section_path=[section],
        section_title=section,
        content="Untrusted candidate content must not supply PRF terms.",
        score=1.0,
    )


def test_prf_uses_repeated_title_terms_from_distinct_same_topic_sources():
    rows = [
        candidate(
            chunk_id="1", url="https://www.gov.uk/student-one", topic="student-visas",
            title="Student maintenance evidence", section="Financial evidence",
        ),
        candidate(
            chunk_id="2", url="https://www.gov.uk/student-two", topic="student-visas",
            title="Student maintenance requirement", section="Financial requirement",
        ),
        candidate(
            chunk_id="3", url="https://www.gov.uk/work", topic="work-visas",
            title="Maintenance sponsorship", section="Financial evidence",
        ),
    ]
    terms = extract_bounded_prf_terms(candidates=rows, selected_topic="student-visas")
    assert "maintenance" in terms
    assert "financial" in terms
    assert "sponsorship" not in terms


def test_prf_skips_single_source_repetition_and_does_not_duplicate_query_terms():
    rows = [
        candidate(
            chunk_id="1", url="https://www.gov.uk/student", topic="student-visas",
            title="Student maintenance evidence", section="Financial evidence",
        ),
        candidate(
            chunk_id="2", url="https://www.gov.uk/student", topic="student-visas",
            title="Student maintenance requirement", section="Financial requirement",
        ),
    ]
    assert extract_bounded_prf_terms(candidates=rows, selected_topic="student-visas") == []
    assert build_prf_query(
        original_query="Student maintenance evidence", terms=["maintenance", "evidence"]
    ) is None
