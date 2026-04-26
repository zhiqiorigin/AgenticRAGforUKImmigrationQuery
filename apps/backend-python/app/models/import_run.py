from datetime import datetime
import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base
from app.models.types import GUID


class ImportRun(Base):
    """Lightweight tracking record for a GOV.UK corpus import."""

    __tablename__ = "import_runs"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    knowledge_base_id = Column(GUID(), ForeignKey("knowledge_bases.id"), nullable=False, index=True)
    source_file = Column(String(1000), nullable=False)
    corpus_version = Column(String(100), nullable=False, index=True)
    status = Column(String(50), nullable=False, default="running", index=True)

    document_count = Column(Integer, nullable=False, default=0)
    chunk_count = Column(Integer, nullable=False, default=0)
    skipped_count = Column(Integer, nullable=False, default=0)
    error_message = Column(Text, nullable=True)

    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    finished_at = Column(DateTime, nullable=True)

    knowledge_base = relationship("KnowledgeBase")
