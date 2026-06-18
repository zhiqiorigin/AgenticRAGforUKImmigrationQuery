"""Lightweight answer/evidence support checks for Reflection Agent."""

import re

from app.schemas.citation import Citation


_STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "be",
    "but",
    "can",
    "for",
    "from",
    "have",
    "in",
    "is",
    "it",
    "may",
    "of",
    "on",
    "or",
    "the",
    "to",
    "uk",
    "visa",
    "you",
}


class AnswerEvidenceSupport:
    """Conservative lexical support check for cited vector answers."""

    def aligned(self, *, answer: str, citations: list[Citation], question: str | None = None) -> bool:
        if not citations:
            return False
        if question and self.topic_mismatch(question=question, citations=citations):
            return False

        answer_terms = self._terms(answer)
        if not answer_terms:
            return True

        evidence_terms = self._terms(
            " ".join(
                item
                for citation in citations
                for item in [
                    citation.title,
                    citation.section_title,
                    citation.snippet,
                    citation.category,
                ]
                if item
            )
        )
        return bool(answer_terms & evidence_terms)

    def topic_mismatch(self, *, question: str, citations: list[Citation]) -> bool:
        """Return true when evidence is clearly unrelated to the question topic.

        This is intentionally narrow. It catches out-of-domain questions and a
        few route-specific fast-set failures where adjacent GOV.UK topics share
        generic words such as "sponsor", "appeal", or "documents".
        """
        normalized_question = question.lower()
        evidence_text = self._evidence_text(citations)
        for profile in self._topic_profiles():
            if not any(marker in normalized_question for marker in profile["question"]):
                continue
            if any(marker in normalized_question for marker in profile.get("exclude_question", ())):
                continue
            has_support = any(marker in evidence_text for marker in profile["support"])
            has_adjacent = any(marker in evidence_text for marker in profile["adjacent"])
            if has_adjacent and not has_support:
                return True

        impossible_markers = [
            "mars",
            "moon",
            "another planet",
            "interplanetary",
            "space settlement",
            "settle on a planet",
        ]
        if not any(marker in normalized_question for marker in impossible_markers):
            return False
        return not any(marker in evidence_text for marker in impossible_markers)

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

    def _topic_profiles(self) -> list[dict[str, tuple[str, ...]]]:
        return [
            {
                "question": ("right to rent",),
                "support": ("right to rent", "prove your right to rent"),
                "adjacent": ("right to work", "employer", "check someone's immigration status"),
            },
            {
                "question": ("skilled worker", "ilr", "indefinite leave", "settlement"),
                "support": (
                    "indefinite leave to remain if you have a skilled worker visa",
                    "skilled worker",
                    "settle permanently",
                    "5 years",
                ),
                "adjacent": ("priority service", "super priority", "faster decision"),
            },
            {
                "question": ("skilled worker", "document", "documents", "certificate of sponsorship"),
                "support": (
                    "skilled worker visa",
                    "certificate of sponsorship reference number",
                    "valid passport",
                    "job title",
                    "annual salary",
                    "occupation code",
                    "sponsor licence number",
                ),
                "adjacent": (
                    "seasonal worker",
                    "temporary work",
                    "horticulture",
                    "health and care worker",
                    "what is a certificate of sponsorship",
                ),
            },
            {
                "question": ("homes for ukraine", "ukraine sponsorship scheme"),
                "support": ("homes for ukraine", "ukraine sponsorship scheme", "ukrainian national"),
                "adjacent": (
                    "creative worker",
                    "certificate of sponsorship",
                    "right to work",
                    "permission extension",
                    "eu settlement scheme family permit",
                ),
            },
            {
                "question": ("appeal", "refused", "refusal", "decision letter"),
                "support": ("appeal against a visa or immigration decision", "decision letter"),
                "adjacent": ("upper tribunal", "first-tier tribunal refuses", "permission to appeal"),
            },
            {
                "question": ("standard visitor", "study", "course"),
                "exclude_question": ("not standard visitor", "not a standard visitor"),
                "support": ("standard visitor", "visit to study", "permitted study", "up to 6 months"),
                "adjacent": ("student visa", "child student", "confirmation of acceptance for studies"),
            },
        ]

    def _terms(self, text: str) -> set[str]:
        return {
            token
            for token in re.findall(r"[a-z0-9]+", text.lower())
            if len(token) > 2 and token not in _STOPWORDS
        }
