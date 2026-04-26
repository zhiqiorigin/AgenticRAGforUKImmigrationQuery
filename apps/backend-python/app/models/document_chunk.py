from datetime import datetime
import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.config import settings
from app.database import Base
from app.models.types import GUID, JSON_OBJECT, vector_column_type


class DocumentChunk(Base):
    """Searchable chunk with citation-friendly metadata."""

    __tablename__ = "document_chunks"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    knowledge_base_id = Column(GUID(), ForeignKey("knowledge_bases.id"), nullable=False, index=True)
    document_id = Column(GUID(), ForeignKey("source_documents.id"), nullable=False, index=True)

    chunk_index = Column(Integer, nullable=False)
    section_title = Column(String(500), nullable=True)
    content = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=False, index=True)
    embedding = Column(vector_column_type(settings.embedding_dimensions), nullable=False)
    token_count = Column(Integer, nullable=True)
    url = Column(String(1000), nullable=False)
    category = Column(String(150), nullable=True, index=True)
    metadata_json = Column("metadata", JSON_OBJECT, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    knowledge_base = relationship("KnowledgeBase")
    document = relationship("SourceDocument")
