"""Evidence packaging helpers for Policy Evidence and Reflection agents."""

import re

from app.core.agent.reflection.contracts import EvidencePack
from app.schemas.citation import Citation


LOW_EVIDENCE_SCORE_THRESHOLD = 0.15
_STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "can",
    "do",
    "does",
    "for",
    "from",
    "how",
    "i",
    "in",
    "is",
    "it",
    "my",
    "of",
    "on",
    "or",
    "the",
    "to",
    "uk",
    "visa",
    "what",
    "when",
    "with",
    "you",
}


class EvidencePackBuilder:
    def from_citations(
        self,
        citations: list[Citation],
        *,
        question: str | None = None,
        answer: str | None = None,
        selected_tool: str | None = None,
        matched_rule_id: str | None = None,
        missing_evidence: list[str] | None = None,
    ) -> EvidencePack:
        supporting_citations = self.supporting_citations(
            citations,
            question=question,
            answer=answer,
        )
        evidence_sufficiency = self._evidence_sufficiency(supporting_citations, matched_rule_id=matched_rule_id)
        return EvidencePack(
            citations=supporting_citations,
            retrieved_sources=[self._retrieved_source(citation) for citation in supporting_citations],
            selected_tool=selected_tool,
            matched_rule_id=matched_rule_id,
            evidence_sufficiency=evidence_sufficiency,
            missing_evidence=missing_evidence or [],
        )

    def supporting_citations(
        self,
        citations: list[Citation],
        *,
        question: str | None = None,
        answer: str | None = None,
    ) -> list[Citation]:
        if not citations:
            return []

        query_terms = self._terms(" ".join(item for item in [question, answer] if item))
        if not query_terms:
            return list(citations)

        return sorted(
            citations,
            key=lambda citation: self._support_score(citation, query_terms),
            reverse=True,
        )

    def _evidence_sufficiency(self, citations: list[Citation], *, matched_rule_id: str | None) -> str:
        if matched_rule_id:
            return "sufficient"
        if not citations:
            return "insufficient"
        best_score = max(citation.score for citation in citations)
        if best_score < LOW_EVIDENCE_SCORE_THRESHOLD:
            return "low"
        return "sufficient"

    def _support_score(self, citation: Citation, query_terms: set[str]) -> tuple[float, float]:
        citation_terms = self._terms(
            " ".join(
                item
                for item in [
                    citation.title,
                    citation.section_title,
                    citation.snippet,
                    citation.category,
                ]
                if item
            )
        )
        overlap = len(query_terms & citation_terms)
        return (float(overlap), citation.score)

    def _terms(self, text: str) -> set[str]:
        return {
            token
            for token in re.findall(r"[a-z0-9]+", text.lower())
            if len(token) > 2 and token not in _STOPWORDS
        }

    def _retrieved_source(self, citation: Citation) -> dict:
        return {
            "source_id": citation.source_id,
            "title": citation.title,
            "url": citation.url,
            "section_title": citation.section_title,
            "category": citation.category,
            "score": citation.score,
        }
