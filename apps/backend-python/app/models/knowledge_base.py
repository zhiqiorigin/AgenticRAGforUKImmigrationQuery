from datetime import datetime
import uuid

from sqlalchemy import Boolean, Column, DateTime, Integer, String

from app.config import settings
from app.database import Base
from app.models.types import GUID


class KnowledgeBase(Base):
    """Versioned corpus configuration for UK immigration guidance."""

    __tablename__ = "knowledge_bases"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, index=True)
    domain = Column(String(100), nullable=False, default="uk_immigration", index=True)
    source = Column(String(100), nullable=False, default="govuk", index=True)
    source_base_url = Column(String(500), nullable=False)
    version_label = Column(String(100), nullable=False, index=True)

    embedding_provider = Column(String(50), nullable=False, default=settings.embedding_provider)
    embedding_model = Column(String(100), nullable=False, default=settings.embedding_model)
    embedding_dimensions = Column(Integer, nullable=False, default=settings.embedding_dimensions)

    chunking_strategy = Column(String(50), nullable=False, default="recursive")
    chunk_size = Column(Integer, nullable=False, default=settings.default_chunk_size)
    chunk_overlap = Column(Integer, nullable=False, default=settings.default_chunk_overlap)

    retrieval_strategy = Column(String(50), nullable=False, default="vector")
    top_k = Column(Integer, nullable=False, default=settings.default_top_k)
    is_active = Column(Boolean, nullable=False, default=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
