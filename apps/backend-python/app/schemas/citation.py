from pydantic import BaseModel, Field


class Citation(BaseModel):
    source_id: str
    title: str
    url: str
    category: str | None = None
    topic_name: str | None = None
    topic_slug: str | None = None
    category_path: list[str] = Field(default_factory=list)
    section_path: list[str] = Field(default_factory=list)
    section_title: str | None = None
    snippet: str
    score: float
