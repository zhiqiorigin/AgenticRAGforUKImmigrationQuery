from dataclasses import dataclass, field
from typing import Literal

from app.core.agent_v2.contracts.evidence import EvidenceGap


EvidenceGateVerdict = Literal["accept", "retry", "clarify", "no_evidence", "refuse"]
ReflectionVerdict = Literal["approve", "revise", "partial", "refuse"]
ScopeStatus = Literal["in_scope", "out_of_scope", "unsafe_request"]
ScopeNextAction = Literal["continue", "clarify", "redirect", "refuse"]


@dataclass(frozen=True)
class ScopeRouteDecision:
    scope: ScopeStatus
    next_action: ScopeNextAction
    reason_code: str
    route_id: str | None = None
    intent: str = "general"
    required_facts: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class EvidenceGateDecision:
    verdict: EvidenceGateVerdict
    failed_checks: list[str] = field(default_factory=list)
    evidence_gap: EvidenceGap | None = None


@dataclass(frozen=True)
class ValidatedRevisionFeedback:
    issue_type: str
    failed_claim: str
    evidence_ids: list[str] = field(default_factory=list)
    evidence_relation: str = "unsupported"
    instruction: str = ""


@dataclass(frozen=True)
class ReflectionDecision:
    verdict: ReflectionVerdict
    checks: dict[str, bool] = field(default_factory=dict)
    failed_checks: list[str] = field(default_factory=list)
    missing_answer_points: list[str] = field(default_factory=list)
    unsupported_claims: list[str] = field(default_factory=list)
    overgeneralized_claims: list[str] = field(default_factory=list)
    revision_instruction: str | None = None
    validated_revision: ValidatedRevisionFeedback | None = None


# Compatibility aliases for existing internal imports while callers migrate to
# the clearer Reflection naming.
CriticDecision = ReflectionDecision
CriticVerdict = ReflectionVerdict
