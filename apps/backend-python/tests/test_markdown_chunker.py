from types import SimpleNamespace

from app.core.vectorization.chunker import Chunker
from app.core.vectorization.markdown_chunker import MarkdownChunker
from app.core.vectorization.service import VectorizationService


def test_markdown_chunker_preserves_heading_path():
    text = """Intro before headings.

## Eligibility

You must meet the main requirement.

### Documents

- Passport
- Proof of funds
"""

    chunks = MarkdownChunker(chunk_size=1000, chunk_overlap=0).chunk(
        text=text,
        document_title="Example visa",
    )

    assert chunks[0].section_title == "Example visa"
    assert chunks[0].content == "Intro before headings."
    assert chunks[1].section_title == "Eligibility"
    assert chunks[1].section_path == ["Eligibility"]
    assert chunks[1].content.startswith("## Eligibility")
    assert chunks[2].section_title == "Documents"
    assert chunks[2].section_path == ["Eligibility", "Documents"]
    assert chunks[2].content.startswith("## Eligibility\n\n### Documents")
    assert "- Passport" in chunks[2].content


def test_markdown_chunker_repeats_heading_context_for_long_sections():
    text = "## Eligibility\n\n" + "\n\n".join(f"Requirement {index}: details." for index in range(20))

    chunks = MarkdownChunker(chunk_size=120, chunk_overlap=0).chunk(
        text=text,
        document_title="Example visa",
    )

    assert len(chunks) > 1
    assert all(chunk.section_title == "Eligibility" for chunk in chunks)
    assert all(chunk.content.startswith("## Eligibility") for chunk in chunks)
    assert [chunk.split_index for chunk in chunks] == list(range(len(chunks)))


def test_vectorization_service_uses_markdown_sections_and_category_path():
    service = VectorizationService.__new__(VectorizationService)
    document = SimpleNamespace(
        title="Example visa",
        category="Work in the UK",
        page_type="guidance",
        url="https://www.gov.uk/example-visa",
        metadata_json={
            "text_format": "markdown",
            "topic_id": 3,
            "topic_name": "Work in the UK",
            "category_path": ["Work in the UK", "Skilled Worker visa"],
            "category_path_ids": [3, 42],
        },
    )

    chunks = service._chunk_document(
        document=document,
        cleaned_text="## Eligibility\n\nYou must have a certificate of sponsorship.",
        chunk_size=1000,
        chunk_overlap=0,
        fallback_chunker=Chunker(chunk_size=1000, chunk_overlap=0),
    )
    embedding_text = service._build_embedding_text(document=document, chunk=chunks[0])
    metadata = service._build_chunk_metadata(document=document, chunk=chunks[0])

    assert chunks[0].section_title == "Eligibility"
    assert "Topic: Work in the UK" in embedding_text
    assert "Category path: Work in the UK > Skilled Worker visa" in embedding_text
    assert "Section: Eligibility" in embedding_text
    assert metadata["topic_name"] == "Work in the UK"
    assert metadata["category_path"] == ["Work in the UK", "Skilled Worker visa"]
    assert metadata["section_path"] == ["Eligibility"]
    assert metadata["chunker_version"] == "markdown-heading-recursive.v1"
    assert metadata["sparse_analyzer_version"] == "bm25-tokenizer.v1"
    assert metadata["index_generation"].startswith("markdown-heading-recursive.v1:")
