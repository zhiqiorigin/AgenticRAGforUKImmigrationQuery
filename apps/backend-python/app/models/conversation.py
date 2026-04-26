from datetime import datetime
import uuid

from sqlalchemy import Column, DateTime, String

from app.database import Base
from app.models.types import GUID


class Conversation(Base):
    """A multi-turn chat session."""

    __tablename__ = "conversations"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    mode = Column(String(50), nullable=False, default="rag")
    visa_category = Column(String(150), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
