from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from sqlalchemy.orm import Session

from app.core.retrieval.service import RetrievalResult


@dataclass(frozen=True)
class RetrievalMethodInput:
    db: Session
    query: str
    limit: int
    knowledge_base_id: str | None = None
    category: str | None = None
    namespace: str | None = None
    route_id: str | None = None


@dataclass(frozen=True)
class RetrievalMethodOutput:
    method: str
    results: list[RetrievalResult]
    trace: dict = field(default_factory=dict)


class RetrievalMethod(Protocol):
    async def retrieve(self, request: RetrievalMethodInput) -> RetrievalMethodOutput: ...
