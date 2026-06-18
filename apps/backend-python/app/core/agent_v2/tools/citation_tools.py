from __future__ import annotations

from app.core.verification.citation_verifier import CitationVerifier
from app.schemas.citation import Citation


class AgentV2CitationTools:
    def __init__(self, *, citation_verifier: CitationVerifier | None = None):
        self.citation_verifier = citation_verifier or CitationVerifier()

    def verify(
        self,
        *,
        answer: str,
        citations: list[Citation],
        selected_tool: str | None,
        matched_rule_id: str | None = None,
    ):
        return self.citation_verifier.verify(
            answer=answer,
            citations=citations,
            selected_tool=selected_tool,
            matched_rule_id=matched_rule_id,
        )
