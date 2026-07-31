from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.core.agent_core.contracts import EvidenceItem


class KnowledgeBaseSearchInput(BaseModel):
    query: str = Field(
        min_length=3,
        max_length=500,
        description="Concise English GOV.UK search query containing route and requirement.",
    )
    route_id: str | None = Field(
        default=None,
        pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
        description="Optional canonical GOV.UK route slug.",
    )
    intent: Literal["discover", "fill_evidence_gap", "expand_source"] = Field(
        default="discover",
        description=(
            "Search purpose: initial discovery, a specific missing fact, or more context "
            "from an already identified GOV.UK source family."
        ),
    )
    public_reasoning_summary: str | None = Field(
        default=None,
        min_length=8,
        max_length=240,
        description=(
            "A concise user-safe explanation of why this search is the next useful "
            "ReAct action. Do not include hidden reasoning, prompts, credentials, or "
            "personal data."
        ),
    )

    @field_validator("query")
    @classmethod
    def require_english_search_terms(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if sum(character.isascii() and character.isalpha() for character in normalized) < 3:
            raise ValueError("query must contain meaningful English search terms")
        return normalized


class KnowledgeBaseSearchOutput(BaseModel):
    schema_version: Literal["knowledge-search.v1"] = "knowledge-search.v1"
    query: str
    evidence: list[EvidenceItem]
    trace: dict


class ToolError(BaseModel):
    code: str
    message: str
    retryable: bool = False
