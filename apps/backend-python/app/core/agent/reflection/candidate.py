"""Candidate answer factory for reflection input."""

from app.core.agent.reflection.contracts import CandidateAnswer, EvidencePack
from app.schemas.citation import Citation


class CandidateAnswerFactory:
    def build(
        self,
        *,
        question: str,
        answer: str,
        citations: list[Citation],
        selected_tool: str | None,
        evidence_pack: EvidencePack,
        matched_rule_id: str | None = None,
        extracted_facts: dict | None = None,
    ) -> CandidateAnswer:
        return CandidateAnswer(
            question=question,
            answer=answer,
            citations=citations,
            selected_tool=selected_tool,
            evidence_pack=evidence_pack,
            matched_rule_id=matched_rule_id,
            extracted_facts=extracted_facts or {},
        )
