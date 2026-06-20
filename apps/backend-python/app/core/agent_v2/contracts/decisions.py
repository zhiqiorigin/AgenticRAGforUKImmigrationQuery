from dataclasses import dataclass, field
from typing import Literal


CriticVerdict = Literal["approve", "retry_retrieval", "revise_once", "clarify", "refuse_no_evidence"]


@dataclass(frozen=True)
class CriticDecision:
    verdict: CriticVerdict
    checks: dict[str, bool] = field(default_factory=dict)
    unsupported_claims: list[str] = field(default_factory=list)
    revision_instruction: str | None = None

