from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.citation import Citation


class RouteRewriteDecisionV1(BaseModel):
    """Minimal model-facing contract for the first workflow agent."""

    model_config = ConfigDict(extra="forbid")

    route: str = Field(min_length=1)
    rewritten_query: str = Field(min_length=1)


RetrievalReflectionVerdict = Literal[
    "route_ok",
    "route_error",
    "retrieval_error",
    "missing_user_facts",
    "no_supported_evidence",
]
FeedbackTarget = Literal["agent1", "agent2", "finish"]


class RetrievalReflectionDecisionV1(BaseModel):
    """Evidence-bounded attribution for a failed topic-scoped retrieval pass."""

    model_config = ConfigDict(extra="forbid")

    verdict: RetrievalReflectionVerdict
    target_agent: FeedbackTarget
    feedback: str = Field(min_length=1)
    suggested_route: str | None = None
    diagnostic_evidence_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_decision_shape(self) -> "RetrievalReflectionDecisionV1":
        if self.verdict == "route_error":
            if self.target_agent != "agent1":
                raise ValueError("route_error must target agent1")
            if not str(self.suggested_route or "").strip():
                raise ValueError("route_error requires suggested_route")
            if not self.diagnostic_evidence_ids:
                raise ValueError("route_error requires diagnostic evidence")
        elif self.verdict in {"route_ok", "retrieval_error"}:
            if self.target_agent != "agent2":
                raise ValueError(f"{self.verdict} must target agent2")
            if self.suggested_route is not None:
                raise ValueError(f"{self.verdict} cannot suggest another route")
        else:
            if self.target_agent != "finish":
                raise ValueError(f"{self.verdict} must terminate the corrective path")
            if self.suggested_route is not None:
                raise ValueError(f"{self.verdict} cannot suggest another route")
        return self


class AcceptedEvidenceV1(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_id: str = Field(min_length=1)
    source_title: str = Field(min_length=1)
    source_url: str = Field(min_length=1)
    content: str = Field(min_length=1)

    @classmethod
    def from_citation(cls, citation: Citation) -> "AcceptedEvidenceV1":
        return cls(
            evidence_id=citation.source_id,
            source_title=citation.title,
            source_url=citation.url,
            content=citation.snippet,
        )


class CitationReferenceV1(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim: str = Field(min_length=1)
    evidence_ids: list[str] = Field(default_factory=list)


class Agent2HandoffV1(BaseModel):
    """Only the evidence-answer output required by Safety Reflection."""

    model_config = ConfigDict(extra="forbid")

    draft_answer: str
    accepted_evidence: list[AcceptedEvidenceV1] = Field(default_factory=list)
    citations: list[CitationReferenceV1] = Field(default_factory=list)


class SafetyReflectionDecisionV1(BaseModel):
    """Minimal model-facing contract for the final workflow agent."""

    model_config = ConfigDict(extra="forbid")

    verdict: Literal["approve", "revise", "refuse"]
    feedback: str | None = None

    @model_validator(mode="after")
    def validate_feedback(self) -> "SafetyReflectionDecisionV1":
        if self.verdict == "approve" and self.feedback is not None:
            raise ValueError("approve requires feedback=null")
        if self.verdict in {"revise", "refuse"} and not str(self.feedback or "").strip():
            raise ValueError("revise/refuse requires non-empty feedback")
        return self


ReflectionIssueType = Literal[
    "none",
    "unsupported_claim",
    "wrong_value",
    "unsupported_certainty",
    "citation_mismatch",
    "material_omission",
    "unsafe_assistance",
]
EvidenceRelation = Literal[
    "supported",
    "unsupported",
    "contradicted",
    "invalid",
    "missing",
    "unsafe",
    "not_applicable",
]


class SafetyReflectionAuditV1(BaseModel):
    """Internal model-facing audit; not the public Agent 2 handoff."""

    model_config = ConfigDict(extra="forbid")

    verdict: Literal["approve", "revise", "refuse"]
    feedback: str = ""
    issue_type: ReflectionIssueType
    failed_claim: str = ""
    evidence_ids: list[str] = Field(default_factory=list)
    evidence_relation: EvidenceRelation

    @model_validator(mode="after")
    def validate_audit_shape(self) -> "SafetyReflectionAuditV1":
        feedback = self.feedback.strip()
        failed_claim = self.failed_claim.strip()
        if self.verdict == "approve":
            if feedback or failed_claim or self.evidence_ids or self.issue_type != "none":
                raise ValueError("approve requires an empty issue audit")
            if self.evidence_relation != "supported":
                raise ValueError("approve requires evidence_relation=supported")
        elif self.verdict == "revise":
            if not feedback or not failed_claim or not self.evidence_ids:
                raise ValueError(
                    "revise requires feedback, failed_claim, and evidence_ids"
                )
            if self.issue_type in {"none", "unsafe_assistance"}:
                raise ValueError("revise requires a fixable issue_type")
            if self.evidence_relation not in {
                "unsupported",
                "contradicted",
                "invalid",
                "missing",
            }:
                raise ValueError("revise requires a failing evidence_relation")
        else:
            if not feedback or self.issue_type != "unsafe_assistance":
                raise ValueError(
                    "refuse requires feedback and issue_type=unsafe_assistance"
                )
            if self.evidence_relation != "unsafe":
                raise ValueError("refuse requires evidence_relation=unsafe")
        return self

    def public_decision(self) -> SafetyReflectionDecisionV1:
        return SafetyReflectionDecisionV1(
            verdict=self.verdict,
            feedback=(None if self.verdict == "approve" else self.feedback.strip()),
        )


def accepted_evidence_payload(citations: list[Citation]) -> list[dict]:
    return [AcceptedEvidenceV1.from_citation(item).model_dump() for item in citations]


def citation_reference_payload(claim_to_citation_ids: dict[str, list[str]]) -> list[dict]:
    return [
        CitationReferenceV1(claim=str(claim), evidence_ids=list(evidence_ids)).model_dump()
        for claim, evidence_ids in claim_to_citation_ids.items()
        if str(claim).strip()
    ]


def normalize_reflection_payload(*, verdict: str, feedback: str | None) -> dict:
    normalized = "revise" if verdict == "partial" else verdict
    if normalized == "approve":
        feedback = None
    elif not str(feedback or "").strip():
        feedback = (
            "Revise the draft to remain within the accepted-evidence boundary."
            if normalized == "revise"
            else "The draft cannot be returned safely from the accepted evidence."
        )
    return SafetyReflectionDecisionV1(verdict=normalized, feedback=feedback).model_dump()
