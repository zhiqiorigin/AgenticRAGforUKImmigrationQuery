from app.core.rag.citation_builder import CitationBuilder
from app.core.retrieval.service import RetrievalResult


def test_citation_builder_includes_topic_and_category_path():
    result = RetrievalResult(
        chunk_id="chunk-1",
        document_id="doc-1",
        title="Skilled Worker visa",
        url="https://www.gov.uk/skilled-worker-visa",
        category="Work in the UK",
        topic_name="Work in the UK",
        topic_slug="work-visas",
        category_path=["Work in the UK", "Skilled Worker visa"],
        section_path=["Eligibility"],
        section_title="Eligibility",
        content="You must have a certificate of sponsorship.",
        score=0.91,
        vector_rank=2,
        bm25_rank=1,
        bm25_score=3.5,
    )

    citation = CitationBuilder().build([result])[0]

    assert citation.topic_name == "Work in the UK"
    assert citation.topic_slug == "work-visas"
    assert citation.category_path == ["Work in the UK", "Skilled Worker visa"]
    assert citation.section_path == ["Eligibility"]
    assert citation.section_title == "Eligibility"
