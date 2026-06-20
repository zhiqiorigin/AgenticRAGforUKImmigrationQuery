"""Conservative answer/evidence support checks owned by agent_v2."""

import re

from app.core.retrieval.support_registry import RouteIntentSupportRegistry
from app.schemas.citation import Citation


_STOPWORDS = {
    "a", "an", "and", "are", "as", "be", "but", "can", "for", "from", "have", "in", "is", "it",
    "may", "of", "on", "or", "the", "to", "uk", "visa", "you",
}


class AnswerEvidenceSupport:
    def __init__(self, support_registry: RouteIntentSupportRegistry | None = None):
        self.support_registry = support_registry or RouteIntentSupportRegistry()

    def aligned(self, *, answer: str, citations: list[Citation], question: str | None = None) -> bool:
        if not citations:
            return False
        if question and self.topic_mismatch(question=question, citations=citations):
            return False
        answer_terms = self._terms(answer)
        if not answer_terms:
            return True
        evidence_terms = self._terms(self._evidence_text(citations))
        return bool(answer_terms & evidence_terms)

    def topic_mismatch(self, *, question: str, citations: list[Citation]) -> bool:
        if not citations or not question.strip():
            return False
        statuses = {
            self.support_registry.classify(
                category=citation.category,
                question=question,
                answer_point=question,
                citation=citation,
            )
            for citation in citations
        }
        return "supported" not in statuses and bool(statuses & {"adjacent", "conflicting", "irrelevant"})

    def _evidence_text(self, citations: list[Citation]) -> str:
        return " ".join(
            item
            for citation in citations
            for item in [
                citation.title,
                citation.section_title,
                citation.snippet,
                citation.category,
                citation.topic_name,
                citation.topic_slug,
                citation.url,
                " ".join(citation.category_path),
                " ".join(citation.section_path),
            ]
            if item
        ).lower()

    def _terms(self, text: str) -> set[str]:
        return {
            token
            for token in re.findall(r"[a-z0-9]+", text.lower())
            if len(token) > 2 and token not in _STOPWORDS
        }
