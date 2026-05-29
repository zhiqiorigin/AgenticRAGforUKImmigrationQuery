"""Lightweight deterministic reranking for vector retrieval results."""

import re


class RetrievalReranker:
    rrf_k = 60

    def score(
        self,
        *,
        query: str,
        title: str,
        distance: float,
        vector_rank: int | None = None,
        bm25_rank: int | None = None,
        bm25_score: float = 0.0,
        topic_name: str | None = None,
        section_title: str | None = None,
        category_path: list[str] | None = None,
        section_path: list[str] | None = None,
    ) -> float:
        metadata_text = " ".join(
            part
            for part in [
                title,
                topic_name or "",
                section_title or "",
                " ".join(category_path or []),
                " ".join(section_path or []),
            ]
            if part
        )
        vector_score = 1 - float(distance)
        lexical_score = min(bm25_score / 10, 1.0)
        fused_rank_score = self._rrf_score(vector_rank) + self._rrf_score(bm25_rank)
        return round(
            (0.7 * vector_score)
            + (0.2 * lexical_score)
            + (10 * fused_rank_score)
            + self._title_boost(query, metadata_text)
            + self._intent_section_boost(query=query, metadata_text=metadata_text)
            + self._section_path_boost(query=query, section_path=section_path or []),
            4,
        )

    def _rrf_score(self, rank: int | None) -> float:
        if rank is None:
            return 0.0
        return 1 / (self.rrf_k + rank)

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
        if any(term in query for term in ["document", "documents", "passport", "certificate of sponsorship"]):
            if any(term in title for term in ["document", "documents", "passport", "certificate of sponsorship"]):
                boost += 0.12
            if any(term in title for term in ["money", "knowledge of english", "financial requirement"]):
                boost -= 0.06
        if any(term in query for term in ["course", "study", "student visa"]) and "visit to study" in title:
            boost += 0.12

        return boost

    def _section_path_boost(self, *, query: str, section_path: list[str]) -> float:
        if not section_path:
            return 0.0

        query_text = query.lower()
        path_text = " ".join(section_path).lower()
        query_tokens = set(self._tokens(query))
        path_tokens = set(self._tokens(path_text))
        overlap = len(query_tokens & path_tokens)
        boost = min(overlap * 0.03, 0.12)

        route_phrases = [
            "standard visitor",
            "skilled worker",
            "seasonal worker",
            "student visa",
            "graduate visa",
            "family visa",
        ]
        for phrase in route_phrases:
            if phrase in query_text and phrase in path_text:
                boost += 0.12
            elif phrase in path_text and any(other in query_text for other in route_phrases if other != phrase):
                boost -= 0.08

        topic_mismatches = [
            (("standard visitor", "visitor visa", "visit the uk"), ("student visa", "study in the uk")),
            (("skilled worker",), ("seasonal worker",)),
        ]
        for query_group, path_group in topic_mismatches:
            if any(item in query_text for item in query_group) and any(item in path_text for item in path_group):
                boost -= 0.12
            if any(item in query_text for item in path_group) and any(item in path_text for item in query_group):
                boost -= 0.12

        return max(min(boost, 0.22), -0.18)

    def _intent_section_boost(self, *, query: str, metadata_text: str) -> float:
        query_text = query.lower()
        metadata = metadata_text.lower()
        boost = 0.0
        if any(term in query_text for term in ["document", "documents", "passport", "certificate of sponsorship"]):
            if any(term in metadata for term in ["document", "documents", "passport", "certificate of sponsorship"]):
                boost += 0.16
            if any(term in metadata for term in ["money", "knowledge of english", "financial requirement"]):
                boost -= 0.12
        if any(term in query_text for term in ["course", "study"]) and "visit to study" in metadata:
            boost += 0.14
        return max(min(boost, 0.2), -0.16)

    def _tokens(self, value: str) -> list[str]:
        stopwords = {"what", "with", "visa", "the", "and", "for", "can", "need", "does", "apply"}
        tokens = re.findall(r"[a-z0-9]+", value.lower())
        return [token for token in tokens if len(token) >= 4 and token not in stopwords]
