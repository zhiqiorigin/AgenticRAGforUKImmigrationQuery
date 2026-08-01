from datetime import datetime
from uuid import uuid4

from app.schemas.document import (
    SourceDocumentDetailResponse,
    SourceDocumentResponse,
)


def _document_payload() -> dict[str, object]:
    return {
        "id": uuid4(),
        "knowledge_base_id": uuid4(),
        "title": "Student visa documents",
        "url": "https://www.gov.uk/student-visa/documents-you-must-provide",
        "category": "student-visas",
        "subcategory": "Documents",
        "page_type": "guide",
        "content_hash": "content-hash",
        "last_crawled_at": datetime(2026, 7, 20),
        "last_updated_at": datetime(2026, 7, 24),
        "created_at": datetime(2026, 7, 25),
        "content": "## Documents\n\nYou must provide your passport and CAS.",
    }


def test_document_list_shape_excludes_content() -> None:
    document = SourceDocumentResponse.model_validate(_document_payload())

    assert "content" not in document.model_dump()
    assert document.last_crawled_at == datetime(2026, 7, 20)
    assert document.last_updated_at == datetime(2026, 7, 24)


def test_document_detail_shape_includes_content() -> None:
    document = SourceDocumentDetailResponse.model_validate(_document_payload())

    assert document.content.startswith("## Documents")
