from datetime import datetime
import uuid

from sqlalchemy import Column, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import relationship

from app.database import Base
from app.models.types import GUID, JSON_OBJECT


class SourceDocument(Base):
    """A GOV.UK source page or guidance section."""

    __tablename__ = "source_documents"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    knowledge_base_id = Column(GUID(), ForeignKey("knowledge_bases.id"), nullable=False, index=True)

    title = Column(String(500), nullable=False, index=True)
    url = Column(String(1000), nullable=False, index=True)
    category = Column(String(150), nullable=True, index=True)
    subcategory = Column(String(150), nullable=True, index=True)
    page_type = Column(String(100), nullable=True)
    content = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=False, index=True)
    last_crawled_at = Column(DateTime, nullable=True)
    last_updated_at = Column(DateTime, nullable=True)
    metadata_json = Column("metadata", JSON_OBJECT, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    knowledge_base = relationship("KnowledgeBase")
