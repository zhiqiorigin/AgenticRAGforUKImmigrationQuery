from datetime import datetime
from pydantic import BaseModel, Field


class GovUkRecord(BaseModel):
    title: str
    url: str
    type: str | None = None
    category_id: int | None = None
    category_name: str | None = None
    category_level: int | None = None
    parent_category_id: int | None = None
    topic_id: int | None = None
    topic_name: str | None = None
    topic_slug: str | None = None
    category_path: list[str] = Field(default_factory=list)
    category_path_ids: list[int] = Field(default_factory=list)
    text: str = Field(default="")
    text_length: int | None = None
    text_format: str | None = None
    sections: list[dict] = Field(default_factory=list)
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
    metadata: dict = Field(default_factory=dict)
