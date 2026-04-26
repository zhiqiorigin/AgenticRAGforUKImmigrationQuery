from pydantic import BaseModel


class Citation(BaseModel):
    source_id: str
    title: str
    url: str
    category: str | None = None
    section_title: str | None = None
    snippet: str
    score: float

