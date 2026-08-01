from __future__ import annotations

from dataclasses import dataclass

from app.core.agent_core.contracts import EvidenceLedger


@dataclass(frozen=True)
class EvidenceGateDecision:
    sufficient: bool
    reason_code: str
    gaps: list[str]


class EvidenceGate:
    def evaluate(self, *, question: str, ledger: EvidenceLedger) -> EvidenceGateDecision:
        if not ledger.accepted:
            return EvidenceGateDecision(
                sufficient=False,
                reason_code="no_accepted_evidence",
                gaps=[f"Direct GOV.UK support for: {question}"],
            )
        unique_urls = {item.url for item in ledger.accepted}
        if not unique_urls:
            return EvidenceGateDecision(
                sufficient=False,
                reason_code="missing_source_provenance",
                gaps=["A traceable GOV.UK source"],
            )
        if any(not url.startswith("https://www.gov.uk/") for url in unique_urls):
            return EvidenceGateDecision(
                sufficient=False,
                reason_code="untrusted_source_provenance",
                gaps=["Evidence from an authorized GOV.UK source"],
            )
        return EvidenceGateDecision(sufficient=True, reason_code="accepted", gaps=[])
