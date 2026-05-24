from dataclasses import dataclass, field
from typing import Any, Literal

from app.schemas.citation import Citation


ReflectionDecision = Literal["approve", "revise", "ask_clarification", "refuse_no_evidence"]


@dataclass(frozen=True)
class EvidencePack:
    citations: list[Citation] = field(default_factory=list)
    retrieved_sources: list[dict[str, Any]] = field(default_factory=list)
    matched_rule_id: str | None = None
    selected_tool: str | None = None
    evidence_sufficiency: str | None = None
    missing_evidence: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class CandidateAnswer:
    question: str
    answer: str
    citations: list[Citation]
    selected_tool: str | None
    evidence_pack: EvidencePack
    matched_rule_id: str | None = None
    extracted_facts: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ReflectionVerdict:
    decision: ReflectionDecision
    checks: dict[str, bool] = field(default_factory=dict)
    unsupported_claims: list[str] = field(default_factory=list)
    revision_instructions: str | None = None
    clarification_question: str | None = None
