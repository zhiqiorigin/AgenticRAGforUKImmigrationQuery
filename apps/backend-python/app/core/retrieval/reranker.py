"""Lightweight deterministic reranking for vector retrieval results."""

import re


class RetrievalReranker:
    def score(self, *, query: str, title: str, distance: float) -> float:
        return round(1 - float(distance) + self._title_boost(query, title), 4)

    def _title_boost(self, query: str, title: str) -> float:
        query_tokens = self._tokens(query)
        title_tokens = set(self._tokens(title))
        if not query_tokens or not title_tokens:
            return 0.0

        normalized_query_raw = query.lower()
        normalized_title_raw = title.lower()

        overlap = sum(1 for token in query_tokens if token in title_tokens)
        boost = min(overlap * 0.025, 0.12)

        normalized_query = " ".join(query_tokens)
        normalized_title = " ".join(self._tokens(title))
        for first, second in zip(query_tokens, query_tokens[1:]):
            phrase = f"{first} {second}"
            if phrase in normalized_title and phrase in normalized_query:
                boost += 0.05

        boost += self._visa_phrase_boost(normalized_query_raw, normalized_title_raw)
        return min(boost, 0.2)

    def _visa_phrase_boost(self, query: str, title: str) -> float:
        phrase_pairs = [
            ("family visa", "family visa"),
            ("student visa", "student visa"),
            ("skilled worker", "skilled worker"),
            ("seasonal worker", "seasonal worker"),
            ("standard visitor", "standard visitor"),
            ("visitor visa", "standard visitor"),
        ]
        boost = 0.0
        for query_phrase, title_phrase in phrase_pairs:
            if query_phrase in query and title_phrase in title:
                boost += 0.15

        if "family visa" in query and "family permit" in title:
            boost -= 0.08

        return boost

    def _tokens(self, value: str) -> list[str]:
        stopwords = {"what", "with", "visa", "the", "and", "for", "can", "need", "does", "apply"}
        tokens = re.findall(r"[a-z0-9]+", value.lower())
        return [token for token in tokens if len(token) >= 4 and token not in stopwords]
