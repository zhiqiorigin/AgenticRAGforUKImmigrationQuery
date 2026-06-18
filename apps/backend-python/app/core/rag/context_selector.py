"""Select the final evidence snippets shown to the RAG answer generator."""

from __future__ import annotations

import re

from app.core.retrieval.service import RetrievalResult


class RAGContextSelector:
    """Keeps LLM context focused without reducing the broader citation pool."""

    _stopwords = {
        "about",
        "after",
        "apply",
        "can",
        "does",
        "from",
        "have",
        "into",
        "need",
        "tell",
        "that",
        "this",
        "what",
        "when",
        "where",
        "will",
        "with",
        "your",
    }
    _route_groups = (
        ("skilled_worker", ("skilled worker",)),
        ("seasonal_worker", ("seasonal worker", "horticulture")),
        ("standard_visitor", ("standard visitor", "visitor visa", "visit to study")),
        ("student", ("student visa", "child student", "confirmation of acceptance for studies", "cas")),
        ("graduate", ("graduate visa", "graduate route")),
        ("global_talent", ("global talent",)),
        ("family_visa", ("family visa", "family visas", "fiance", "fiancee", "partner visa")),
        ("family_permit", ("family permit",)),
        ("eu_settlement", ("eu settlement scheme", "settled status", "pre-settled")),
        ("homes_ukraine", ("homes for ukraine", "ukraine sponsorship scheme", "ukrainian national")),
        ("ukraine_extension", ("ukraine permission extension", "permission extension scheme")),
        ("bno", ("bno", "bn(o)", "british national overseas", "hong kong")),
        ("right_of_abode", ("right of abode",)),
        ("right_to_rent", ("right to rent", "landlord", "rent in england")),
        ("right_to_work", ("right to work", "employer")),
        ("appeal", ("appeal", "tribunal", "decision letter")),
        ("administrative_review", ("administrative review", "reconsideration")),
        ("claim_asylum", ("claim asylum", "asylum in the uk")),
        ("family_reunion", ("family reunion", "refugee family reunion")),
        ("ihs", ("immigration health surcharge", "health surcharge", "ihs")),
    )
    _intent_groups = (
        ("documents", ("document", "documents", "passport", "cas", "certificate of sponsorship")),
        ("fees", ("fee", "fees", "cost", "how much", "surcharge")),
        ("eligibility", ("eligible", "eligibility", "who can apply", "can i apply")),
        ("deadline", ("deadline", "how long", "when", "within", "decision letter")),
        ("dependants", ("dependant", "dependent", "partner", "child", "children")),
        ("salary", ("salary", "going rate", "threshold", "occupation code")),
    )

    def select(self, *, question: str, results: list[RetrievalResult], limit: int) -> list[RetrievalResult]:
        if limit <= 0 or len(results) <= limit:
            return results[: max(0, limit)]

        scored = [
            (self._selection_score(question=question, result=result), index, result)
            for index, result in enumerate(results)
        ]

        if all(score <= 0 for score, _, _ in scored):
            return results[:limit]

        selected: list[RetrievalResult] = []
        skipped: list[RetrievalResult] = []
        url_counts: dict[str, int] = {}
        ranked = sorted(scored, key=lambda item: (item[0], -item[1]), reverse=True)
        for _, _, result in ranked:
            if len(selected) >= limit:
                break
            url_count = url_counts.get(result.url, 0)
            if url_count >= 3:
                skipped.append(result)
                continue
            selected.append(result)
            url_counts[result.url] = url_count + 1

        for result in skipped:
            if len(selected) >= limit:
                break
            selected.append(result)

        return selected[:limit]

    def _selection_score(self, *, question: str, result: RetrievalResult) -> float:
        metadata_text = self._metadata_text(result)
        evidence_text = f"{metadata_text} {result.content}".lower()
        question_text = question.lower()
        tokens = self._tokens(question)

        metadata_tokens = set(self._tokens(metadata_text))
        content_tokens = set(self._tokens(result.content))
        metadata_overlap = len(tokens & metadata_tokens)
        content_overlap = len(tokens & content_tokens)

        score = result.score
        score += min(metadata_overlap * 0.08, 0.48)
        score += min(content_overlap * 0.025, 0.22)
        score += self._phrase_support(question_text=question_text, evidence_text=evidence_text)
        score += self._intent_support(question_text=question_text, evidence_text=evidence_text)
        score += self._section_answer_boost(question_text=question_text, evidence_text=evidence_text)
        score -= self._route_mismatch_penalty(question_text=question_text, evidence_text=evidence_text)
        return round(score, 4)

    def _phrase_support(self, *, question_text: str, evidence_text: str) -> float:
        boost = 0.0
        for _, phrases in self._route_groups:
            if any(self._contains_positive_phrase(question_text, phrase) for phrase in phrases):
                if any(phrase in evidence_text for phrase in phrases):
                    boost += 0.38
        return min(boost, 0.76)

    def _intent_support(self, *, question_text: str, evidence_text: str) -> float:
        boost = 0.0
        for _, phrases in self._intent_groups:
            if any(phrase in question_text for phrase in phrases):
                if any(phrase in evidence_text for phrase in phrases):
                    boost += 0.16
        return min(boost, 0.36)

    def _section_answer_boost(self, *, question_text: str, evidence_text: str) -> float:
        boost = 0.0
        if any(term in question_text for term in ["fee", "fees", "cost", "how much"]):
            if any(term in evidence_text for term in ["## fees", " fee table", "how much it costs", "apply outside the uk"]):
                boost += 0.28
        if any(term in question_text for term in ["document", "documents", "passport", "show"]):
            if any(
                term in evidence_text
                for term in [
                    "documents you must provide",
                    "documents you'll need",
                    "at border control",
                    "identity document",
                    "passport",
                ]
            ):
                boost += 0.24
        if any(term in question_text for term in ["eligible", "eligibility", "can i apply", "who can apply"]):
            if any(term in evidence_text for term in ["eligibility", "who can apply", "you can apply", "eligible"]):
                boost += 0.24
        if any(term in question_text for term in ["when", "how long", "deadline", "appeal"]):
            if any(term in evidence_text for term in ["decision letter", "how long", "deadline", "within", "appeal"]):
                boost += 0.18
        return min(boost, 0.42)

    def _route_mismatch_penalty(self, *, question_text: str, evidence_text: str) -> float:
        query_groups = {
            name
            for name, phrases in self._route_groups
            if any(self._contains_positive_phrase(question_text, phrase) for phrase in phrases)
        }
        if not query_groups:
            return 0.0

        evidence_groups = {
            name
            for name, phrases in self._route_groups
            if any(phrase in evidence_text for phrase in phrases)
        }
        mismatches = evidence_groups - query_groups
        if not mismatches:
            return 0.0
        if evidence_groups & query_groups:
            return min(len(mismatches) * 0.12, 0.24)
        return min(len(mismatches) * 0.24, 0.6)

    def _metadata_text(self, result: RetrievalResult) -> str:
        return " ".join(
            part
            for part in [
                result.title,
                result.topic_name or "",
                result.category or "",
                " ".join(result.category_path),
                " ".join(result.section_path),
                result.section_title or "",
                result.url,
            ]
            if part
        )

    def _tokens(self, value: str) -> set[str]:
        return {
            token
            for token in re.findall(r"[a-z0-9]+", value.lower())
            if len(token) >= 3 and token not in self._stopwords
        }

    def _contains_positive_phrase(self, text: str, phrase: str) -> bool:
        if phrase not in text:
            return False
        return f"not {phrase}" not in text
