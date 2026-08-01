from __future__ import annotations

from sqlalchemy.orm import Query, Session

from app.models.document_chunk import DocumentChunk
from app.models.source_document import SourceDocument


def candidate_query(db: Session, *, include_distance=None) -> Query:
    columns = [
        DocumentChunk.id,
        DocumentChunk.document_id,
        SourceDocument.title,
        DocumentChunk.url,
        DocumentChunk.category,
        DocumentChunk.metadata_json,
        DocumentChunk.section_title,
        DocumentChunk.content,
    ]
    if include_distance is not None:
        columns.append(include_distance)
    return db.query(*columns).join(
        SourceDocument,
        SourceDocument.id == DocumentChunk.document_id,
    )


def apply_scope(query: Query, *, knowledge_base_id: str | None, namespace: str | None) -> Query:
    if knowledge_base_id:
        query = query.filter(DocumentChunk.knowledge_base_id == knowledge_base_id)
    if namespace:
        query = query.filter(
            (DocumentChunk.category == namespace)
            | (DocumentChunk.metadata_json["topic_name"].as_string() == namespace)
            | (DocumentChunk.metadata_json["topic_slug"].as_string() == namespace)
        )
    return query
