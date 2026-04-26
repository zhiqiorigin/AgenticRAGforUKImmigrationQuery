from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class KnowledgeBaseCreate(BaseModel):
    name: str = Field(default="GOV.UK Immigration Knowledge Base")
    domain: str = "uk_immigration"
    source: str = "govuk"
    source_base_url: str = "https://www.gov.uk/browse/visas-immigration"
    version_label: str = "govuk_immigration_current"


class KnowledgeBaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    domain: str
    source: str
    source_base_url: str
    version_label: str
    embedding_provider: str
    embedding_model: str
    embedding_dimensions: int
    chunking_strategy: str
    chunk_size: int
    chunk_overlap: int
    retrieval_strategy: str
    top_k: int
    is_active: bool
    created_at: datetime
    updated_at: datetime | None = None
