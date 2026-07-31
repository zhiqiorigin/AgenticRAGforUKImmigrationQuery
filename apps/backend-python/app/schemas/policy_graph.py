from typing import Literal

from pydantic import BaseModel, Field


class PolicyGraphCorpus(BaseModel):
    knowledge_base_id: str | None = None
    version_label: str | None = None
    total_documents: int = 0


class PolicyGraphNode(BaseModel):
    id: str
    label: str
    type: Literal["category", "page"]
    parent_id: str | None = None
    category: str | None = None
    url: str | None = None
    child_count: int = 0
    depth: int = Field(ge=1)


class PolicyGraphEdge(BaseModel):
    id: str
    source: str
    target: str
    relationship_type: Literal["contains", "related"] = "contains"


class PolicyGraphBootstrapResponse(BaseModel):
    corpus: PolicyGraphCorpus
    nodes: list[PolicyGraphNode]
    edges: list[PolicyGraphEdge]
