from dataclasses import dataclass, field
from typing import Literal

from app.core.agent_v2.contracts.evidence import EvidenceGap


EvidenceGateVerdict = Literal["accept", "retry", "clarify", "no_evidence"]
ReflectionVerdict = Literal["approve", "revise", "partial", "refuse"]


@dataclass(frozen=True)
class EvidenceGateDecision:
    verdict: EvidenceGateVerdict
    failed_checks: list[str] = field(default_factory=list)
    evidence_gap: EvidenceGap | None = None


@dataclass(frozen=True)
class ReflectionDecision:
    verdict: ReflectionVerdict
    checks: dict[str, bool] = field(default_factory=dict)
    failed_checks: list[str] = field(default_factory=list)
    missing_answer_points: list[str] = field(default_factory=list)
    unsupported_claims: list[str] = field(default_factory=list)
    overgeneralized_claims: list[str] = field(default_factory=list)
    revision_instruction: str | None = None


# Compatibility aliases for existing internal imports while callers migrate to
# the clearer Reflection naming.
CriticDecision = ReflectionDecision
CriticVerdict = ReflectionVerdict
