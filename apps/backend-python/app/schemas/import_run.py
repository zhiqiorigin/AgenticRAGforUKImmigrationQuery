from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict


class ImportRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    knowledge_base_id: UUID
    source_file: str
    corpus_version: str
    status: str
    document_count: int
    chunk_count: int
    skipped_count: int
    error_message: str | None = None
    started_at: datetime
    finished_at: datetime | None = None
