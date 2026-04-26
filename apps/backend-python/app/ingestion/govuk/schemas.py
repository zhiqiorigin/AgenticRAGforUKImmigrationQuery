from datetime import datetime
from pydantic import BaseModel, Field


class GovUkRecord(BaseModel):
    title: str
    url: str
    type: str | None = None
    category_id: int | None = None
    text: str = Field(default="")
    text_length: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class NormalizedGovUkDocument(BaseModel):
    title: str
    url: str
    category: str | None
    subcategory: str | None = None
    page_type: str | None = None
    content: str
    last_crawled_at: datetime | None = None
    last_updated_at: datetime | None = None
    metadata: dict = {}

