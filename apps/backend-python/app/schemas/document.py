from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict


class SourceDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    knowledge_base_id: UUID
    title: str
    url: str
    category: str | None = None
    subcategory: str | None = None
    page_type: str | None = None
    content_hash: str
    created_at: datetime


class SourceDocumentListResponse(BaseModel):
    items: list[SourceDocumentResponse]
    total: int
