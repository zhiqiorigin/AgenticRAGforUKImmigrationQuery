"""Lightweight deterministic reranking for vector retrieval results."""

import re


class RetrievalReranker:
    rrf_k = 60

    def score(
        self,
        *,
        query: str,
        title: str,
        distance: float | None,
        vector_rank: int | None = None,
        bm25_rank: int | None = None,
        bm25_score: float = 0.0,
        topic_name: str | None = None,
        section_title: str | None = None,
        category_path: list[str] | None = None,
        section_path: list[str] | None = None,
        content: str | None = None,
        retrieval_profile: object | None = None,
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
        vector_score = 1 - float(distance) if distance is not None else 0.0
        lexical_score = min(bm25_score / 10, 1.0)
        fused_rank_score = self._normalized_rrf_score(vector_rank, bm25_rank)
        metadata_score = (
            self._title_boost(query, metadata_text)
            + self._intent_section_boost(query=query, metadata_text=metadata_text)
            + self._section_path_boost(query=query, section_path=section_path or [])
            + self._route_specific_adjustment(query=query, metadata_text=metadata_text)
            - self._generic_route_intent_mismatch_penalty(query=query, metadata_text=metadata_text)
        )
        passage_score = self._passage_relevance_boost(query=query, content=content or "")
        return round(
            (self._profile_weight(retrieval_profile, "vector_weight", 0.7) * vector_score)
            + (self._profile_weight(retrieval_profile, "bm25_weight", 0.2) * lexical_score)
            + (self._profile_weight(retrieval_profile, "rrf_weight", 0.08) * fused_rank_score)
            + (self._profile_weight(retrieval_profile, "metadata_weight", 1.0) * metadata_score)
            + (self._profile_weight(retrieval_profile, "passage_weight", 1.0) * passage_score),
            4,
        )

    _route_marker_groups = (
        ("skilled_worker", ("skilled worker",)),
        ("seasonal_worker", ("seasonal worker", "horticulture")),
        ("standard_visitor", ("standard visitor", "visitor visa", "visit to study")),
        ("student", ("student visa", "child student", "confirmation of acceptance for studies", "cas")),
        ("graduate", ("graduate visa", "graduate route")),
        ("global_talent", ("global talent",)),
        ("family_visa", ("family visa", "family visas", "fiance", "fiancee", "partner visa")),
        ("family_permit", ("family permit",)),
        ("eu_settlement", ("eu settlement scheme", "settled status", "pre-settled")),
        ("homes_ukraine", ("homes for ukraine", "ukraine sponsorship scheme")),
        ("ukraine_extension", ("ukraine permission extension", "permission extension scheme")),
        ("bno", ("bno", "bn(o)", "british national overseas", "hong kong")),
        ("right_of_abode", ("right of abode",)),
        ("right_to_rent", ("right to rent", "rent in england")),
        ("right_to_work", ("right to work", "employer")),
        ("appeal", ("appeal", "tribunal", "decision letter")),
        ("administrative_review", ("administrative review", "reconsideration")),
        ("claim_asylum", ("claim asylum", "asylum in the uk")),
        ("family_reunion", ("family reunion", "refugee family reunion")),
        ("ihs", ("immigration health surcharge", "health surcharge", "ihs")),
    )

    _intent_marker_groups = (
        ("documents", ("document", "documents", "passport", "cas", "certificate of sponsorship")),
        ("fees", ("fee", "fees", "cost", "how much", "surcharge")),
        ("eligibility", ("eligible", "eligibility", "who can apply", "can i apply")),
        ("deadline", ("deadline", "how long", "when", "within", "decision letter")),
        ("dependants", ("dependant", "dependent", "partner", "child", "children")),
        ("salary", ("salary", "going rate", "threshold", "occupation code")),
    )

    def _rrf_score(self, rank: int | None) -> float:
        if rank is None:
            return 0.0
        return 1 / (self.rrf_k + rank)

    def _normalized_rrf_score(self, vector_rank: int | None, bm25_rank: int | None) -> float:
        """Normalize two-channel RRF to [0, 1], including missing channels as zero."""
        raw_score = self._rrf_score(vector_rank) + self._rrf_score(bm25_rank)
        maximum_score = 2 * self._rrf_score(1)
        return raw_score / maximum_score if maximum_score else 0.0

    def _profile_weight(self, retrieval_profile: object | None, name: str, fallback: float) -> float:
        value = getattr(retrieval_profile, name, fallback)
        try:
            return float(value)
        except (TypeError, ValueError):
            return fallback

    def _generic_route_intent_mismatch_penalty(self, *, query: str, metadata_text: str) -> float:
        query_text = query.lower()
        metadata = metadata_text.lower()
        penalty = 0.0

        query_routes = self._matching_marker_groups(query_text, self._route_marker_groups, positive_only=True)
        metadata_routes = self._matching_marker_groups(metadata, self._route_marker_groups)
        route_mismatches = metadata_routes - query_routes
        if query_routes and route_mismatches:
            if metadata_routes & query_routes:
                penalty += min(len(route_mismatches) * 0.06, 0.12)
            else:
                penalty += min(len(route_mismatches) * 0.14, 0.34)

        query_intents = self._matching_marker_groups(query_text, self._intent_marker_groups, positive_only=True)
        metadata_intents = self._matching_marker_groups(metadata, self._intent_marker_groups)
        intent_mismatches = metadata_intents - query_intents
        if query_intents and intent_mismatches and not (metadata_intents & query_intents):
            penalty += min(len(intent_mismatches) * 0.06, 0.16)

        return penalty

    def _matching_marker_groups(
        self,
        text: str,
        groups: tuple[tuple[str, tuple[str, ...]], ...],
        *,
        positive_only: bool = False,
    ) -> set[str]:
        matches: set[str] = set()
        for name, markers in groups:
            if any(self._contains_marker(text=text, marker=marker, positive_only=positive_only) for marker in markers):
                matches.add(name)
        return matches

    def _contains_marker(self, *, text: str, marker: str, positive_only: bool) -> bool:
        if marker not in text:
            return False
        if positive_only and f"not {marker}" in text:
            return False
        return True

    def _route_specific_adjustment(self, *, query: str, metadata_text: str) -> float:
        query_text = query.lower()
        metadata = metadata_text.lower()
        adjustment = 0.0
        if "homes for ukraine" in query_text:
            if "homes for ukraine" in metadata and "sponsorship scheme" in metadata:
                adjustment += 0.26
            if "apply for a visa under the ukraine sponsorship scheme" in metadata:
                adjustment += 0.34
            if "uk visa support for ukrainian nationals" in metadata:
                adjustment -= 0.16
            if any(term in metadata for term in ["eu settlement scheme family permit", "family permit"]):
                adjustment -= 0.26
            if any(term in metadata for term in ["creative worker", "certificate of sponsorship"]):
                adjustment -= 0.22
            if any(
                term in metadata
                for term in [
                    "international agreement visa",
                    "religious worker visa",
                    "charity worker visa",
                    "seasonal worker visa",
                    "secondment worker visa",
                    "global business mobility",
                    "licensed sponsor",
                    "sponsor licence",
                    "work in the uk",
                ]
            ):
                adjustment -= 0.3
            if any(term in metadata for term in ["british national overseas", "bno visa", "hong kong"]):
                adjustment -= 0.18
        if "ukraine permission extension" in query_text or "permission extension" in query_text:
            if "ukraine permission extension" in metadata:
                adjustment += 0.38
            if any(term in metadata for term in ["homes for ukraine", "ukraine sponsorship scheme"]):
                adjustment -= 0.2
        if "claim asylum" in query_text or ("asylum" in query_text and "in the uk" in query_text):
            if "claim asylum in the uk" in metadata and any(term in metadata for term in ["apply", "screening"]):
                adjustment += 0.28
            if "as soon as" in metadata and "unsafe" in metadata:
                adjustment += 0.24
            if any(term in metadata for term in ["cancel your asylum claim", "get a decision", "after your screening"]):
                adjustment -= 0.28
        if any(term in query_text for term in ["bno", "bn(o)", "british national overseas", "hong kong"]):
            if "who can apply" in metadata:
                adjustment += 0.14
            if any(term in metadata for term in ["tb test certificate", "documents you'll need to apply"]):
                adjustment -= 0.1
        if "right of abode" in query_text:
            if "right of abode" in metadata:
                adjustment += 0.34
            if any(term in metadata for term in ["british national overseas visa", "hong kong", "bno"]):
                adjustment -= 0.18
        if "family reunion" in query_text and any(term in query_text for term in ["refugee", "asylum"]):
            if "family reunion" in metadata and any(term in metadata for term in ["refugee", "humanitarian protection"]):
                adjustment += 0.36
            if "family visas: apply" in metadata and "adult coming to be cared for" in metadata:
                adjustment -= 0.2
        if "global talent" in query_text:
            if "global talent" in metadata:
                adjustment += 0.34
            if any(term in metadata for term in ["skilled worker", "certificate of sponsorship", "licensed sponsor"]):
                adjustment -= 0.2
        if any(term in query_text for term in ["immigration health surcharge", " ihs ", "health surcharge"]):
            if "pay for uk healthcare as part of your immigration application" in metadata:
                adjustment += 0.22
            if any(term in metadata for term in ["refund", "appeal or ask for an administrative review"]):
                adjustment -= 0.18
        if "appeal" in query_text and any(term in query_text for term in ["refused", "refusal", "decision letter"]):
            if "appeal against a visa or immigration decision" in metadata:
                adjustment += 0.16
            if any(term in metadata for term in ["upper tribunal", "permission to appeal", "first-tier tribunal refuses"]):
                adjustment -= 0.2
        if "right to rent" in query_text:
            if "prove your right to rent in england" in metadata:
                adjustment += 0.36
            if "landlord" in metadata and "share code" in metadata:
                adjustment += 0.18
            if "view and prove your immigration status" in metadata and "right to rent" in metadata:
                adjustment += 0.12
            if any(
                term in metadata
                for term in [
                    "check someone's immigration status",
                    "check someone else's immigration status",
                    "use a different service to check",
                ]
            ):
                adjustment -= 0.36
            if any(term in metadata for term in ["right to work", "employer"]):
                adjustment -= 0.24
            if "transfer your visa" in metadata or "replace your visa" in metadata:
                adjustment -= 0.18
        if "right to work" in query_text:
            if "prove your right to work to an employer" in metadata:
                adjustment += 0.38
            if any(term in metadata for term in ["share code", "british passport", "irish passport", "current or expired"]):
                adjustment += 0.14
            if any(term in metadata for term in ["right to rent", "transfer your visa", "replace your visa"]):
                adjustment -= 0.22
        if any(term in query_text for term in ["medical treatment", "private medical", "medical reasons"]):
            if "visit for medical reasons" in metadata:
                adjustment += 0.36
            if "private medical treatment" in metadata:
                adjustment += 0.18
            if any(term in metadata for term in ["paid engagement", "business activities", "marriage visitor"]):
                adjustment -= 0.2
        return adjustment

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
            ("graduate visa", "graduate visa"),
            ("ukraine", "ukraine"),
            ("homes for ukraine", "homes for ukraine"),
            ("eu settlement scheme", "eu settlement scheme"),
            ("asylum", "asylum"),
            ("administrative review", "administrative review"),
            ("appeal", "appeal"),
            ("right to rent", "right to rent"),
            ("right to work", "right to work"),
            ("border control", "border control"),
            ("passport control", "passport control"),
            ("asylum", "asylum"),
            ("claim asylum", "claim asylum"),
            ("bno", "british national overseas"),
            ("bn(o)", "british national overseas"),
            ("hong kong", "hong kong"),
            ("ihs", "immigration health surcharge"),
            ("immigration health surcharge", "immigration health surcharge"),
            ("right of abode", "right of abode"),
            ("family reunion", "family reunion"),
            ("global talent", "global talent"),
            ("dependant", "dependant"),
            ("dependent", "dependant"),
            ("priority service", "priority service"),
            ("super priority", "super priority"),
            ("graduate visa", "graduate visa"),
            ("graduate route", "graduate visa"),
            ("salary threshold", "salary"),
            ("going rate", "going rate"),
            ("fiance", "fiance"),
            ("fiancee", "fiance"),
            ("medical treatment", "medical"),
            ("private medical treatment", "medical"),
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
        if self._is_negated_student_route_query(query):
            if any(term in title for term in ["student visa", "child student"]):
                boost -= 0.18
            if any(term in title for term in ["standard visitor", "visit to study", "permitted study"]):
                boost += 0.16
        if "eu settlement scheme" in query and "family permit" not in query:
            if "eu settlement scheme" in title:
                boost += 0.22
            if "apply to the eu settlement scheme" in title:
                boost += 0.14
            if "pre-settled status" in query and "settled status" in title:
                boost += 0.12
            if any(term in title for term in ["faster decision", "priority service", "super priority"]):
                boost -= 0.16
        if "skilled worker" in query and any(term in query for term in ["ilr", "indefinite leave", "settlement"]):
            if "skilled worker" in title and any(term in title for term in ["ilr", "indefinite leave", "settlement"]):
                boost += 0.3
            if "skilled worker" in title and any(term in title for term in ["settle permanently", "5 years"]):
                boost += 0.26
            if "eu settlement scheme" in title:
                boost -= 0.18
            if self._is_priority_service_metadata(title) and not self._is_priority_service_query(query):
                boost -= 0.32
        if "appeal" in query:
            if "appeal against a visa or immigration decision" in title:
                boost += 0.34
            if "decision letter" in title or "how long you have to appeal" in title:
                boost += 0.16
            if any(term in query for term in ["visa application was refused", "visa refusal", "refused"]):
                if any(term in title for term in ["upper tribunal", "permission to appeal", "first-tier tribunal refuses"]):
                    boost -= 0.28
            if "reconsideration" in title and "reconsideration" not in query:
                boost -= 0.14
        if any(term in query for term in ["ilr", "indefinite leave", "settlement"]) and any(
            term in title for term in ["ilr", "indefinite leave", "settlement"]
        ):
            boost += 0.16
        if any(term in query for term in ["ihs", "immigration health surcharge", "surcharge"]) and any(
            term in title for term in ["health surcharge", "surcharge", "ihs"]
        ):
            boost += 0.14
            if "refund" in title and not any(term in query for term in ["refund", "refunded"]):
                boost -= 0.16
        if any(term in query for term in ["border control", "passport control", "arriving in the uk"]) and any(
            term in title for term in ["border control", "passport control", "entering the uk"]
        ):
            boost += 0.16
        if any(term in query for term in ["medical treatment", "private medical", "medical reasons"]) and any(
            term in title for term in ["visit for medical reasons", "medical reasons", "standard visitor"]
        ):
            boost += 0.2
        if "asylum" in query and "asylum" in title:
            boost += 0.14
        if ("claim asylum" in query or ("asylum" in query and "in the uk" in query)) and "claim asylum in the uk" in title:
            boost += 0.22
            if any(term in title for term in ["cancel your asylum claim", "get a decision", "after your screening"]):
                boost -= 0.24
        if "right to rent" in query and any(term in title for term in ["right to rent", "view and prove"]):
            boost += 0.16
            if "prove your right to rent in england" in title:
                boost += 0.22
        if "right to rent" in query and any(
            term in title for term in ["check someone's immigration status", "use a different service to check"]
        ):
            boost -= 0.2
        if "right to work" in query and any(term in title for term in ["prove your right to work", "right to work"]):
            boost += 0.26
        if "right to work" in query and any(
            term in title for term in ["right to rent", "check someone's immigration status", "transfer your visa"]
        ):
            boost -= 0.22
        if any(term in query for term in ["dependant", "dependent", "partner or child"]) and any(
            term in title for term in ["dependant", "dependent", "partner", "child"]
        ):
            boost += 0.14
        if any(term in query for term in ["priority service", "super priority", "faster decision"]) and any(
            term in title for term in ["priority service", "super priority", "faster decision"]
        ):
            boost += 0.14
        if any(term in query for term in ["homes for ukraine", "ukraine scheme"]) and any(
            term in title for term in ["homes for ukraine", "ukraine sponsorship", "ukraine scheme"]
        ):
            boost += 0.34
        if "homes for ukraine" in query and "apply for a visa under the ukraine sponsorship scheme" in title:
            boost += 0.34
        if "homes for ukraine" in query and "homes for ukraine" in title:
            boost += 0.18
        if any(term in query for term in ["homes for ukraine", "ukrainian national"]) and any(
            term in title for term in ["creative worker", "certificate of sponsorship"]
        ):
            boost -= 0.26
        if "homes for ukraine" in query and "uk visa support for ukrainian nationals" in title:
            boost -= 0.12
        if "homes for ukraine" in query and any(term in title for term in ["family permit", "eu settlement scheme"]):
            boost -= 0.22
        if "ukraine permission extension" in query or "permission extension" in query:
            if "ukraine permission extension" in title:
                boost += 0.34
            if any(term in title for term in ["homes for ukraine", "ukraine sponsorship scheme", "family permit"]):
                boost -= 0.18
        if any(term in query for term in ["bno", "bn(o)", "british national overseas", "hong kong"]):
            if any(term in title for term in ["british national (overseas) visa", "british national overseas visa"]):
                boost += 0.18
            if "who can apply" in title:
                boost += 0.18
            if any(term in title for term in ["tb test certificate", "documents you'll need to apply"]):
                boost -= 0.1
        if "graduate" in query and "graduate" in title:
            boost += 0.14
        if "right of abode" in query:
            if "right of abode" in title:
                boost += 0.24
            if any(term in title for term in ["british national overseas", "bno", "hong kong"]):
                boost -= 0.16
        if "family reunion" in query:
            if "family reunion" in title:
                boost += 0.26
            if "family visas: apply" in title and "family reunion" not in title:
                boost -= 0.12
        if "global talent" in query:
            if "global talent" in title:
                boost += 0.24
            if any(term in title for term in ["skilled worker", "certificate of sponsorship"]):
                boost -= 0.16
        if any(term in query for term in ["salary threshold", "going rate", "minimum salary"]) and any(
            term in title for term in ["salary", "going rate"]
        ):
            boost += 0.14
        if any(term in query for term in ["fiance", "fiancee"]) and any(term in title for term in ["family visa", "partner"]):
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
            "ukraine",
            "eu settlement scheme",
            "asylum",
            "administrative review",
            "right to rent",
            "right to work",
            "border control",
            "passport control",
            "asylum",
            "british national overseas",
            "bno",
            "hong kong",
            "immigration health surcharge",
            "ihs",
            "dependant",
            "dependent",
            "priority service",
            "super priority",
            "graduate visa",
            "salary threshold",
            "going rate",
            "fiance",
            "fiancee",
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

        if any(term in query_text for term in ["ilr", "indefinite leave", "settlement"]):
            if any(term in path_text for term in ["ilr", "indefinite leave", "settlement", "live permanently"]):
                boost += 0.16
            if "work in the uk" in path_text and not any(
                term in path_text for term in ["ilr", "indefinite leave", "settlement"]
            ):
                boost -= 0.08

        if "eu settlement scheme" in query_text and "family permit" not in query_text:
            if "eu settlement scheme" in path_text or "eu, eea and swiss" in path_text:
                boost += 0.2
            if "apply to the eu settlement scheme" in path_text:
                boost += 0.14
            if "pre-settled status" in query_text and "settled status" in path_text:
                boost += 0.12
            if any(term in path_text for term in ["faster decision", "priority service", "super priority"]):
                boost -= 0.16

        if "skilled worker" in query_text and any(
            term in query_text for term in ["ilr", "indefinite leave", "settlement"]
        ):
            if "skilled worker" in path_text and any(
                term in path_text
                for term in ["ilr", "indefinite leave", "settlement", "live permanently", "settle permanently", "5 years"]
            ):
                boost += 0.24
            if "eu settlement scheme" in path_text:
                boost -= 0.18
            if self._is_priority_service_metadata(path_text) and not self._is_priority_service_query(query_text):
                boost -= 0.24

        if "appeal" in query_text:
            if "appeal against a visa or immigration decision" in path_text:
                boost += 0.28
            if "decision letter" in path_text or "how long you have to appeal" in path_text:
                boost += 0.14
            if any(term in query_text for term in ["visa application was refused", "visa refusal", "refused"]):
                if any(term in path_text for term in ["upper tribunal", "permission to appeal", "first-tier tribunal refuses"]):
                    boost -= 0.24
            if "reconsideration" in path_text and "reconsideration" not in query_text:
                boost -= 0.14

        if any(term in query_text for term in ["border control", "passport control", "arriving in the uk"]):
            if any(term in path_text for term in ["border control", "passport control", "entering the uk"]):
                boost += 0.18
        if any(term in query_text for term in ["medical treatment", "private medical", "medical reasons"]):
            if any(term in path_text for term in ["visit for medical reasons", "private medical treatment"]):
                boost += 0.2

        if "asylum" in query_text:
            if "asylum" in path_text or "seek protection" in path_text:
                boost += 0.16
            if "claim asylum in the uk" in path_text and any(term in path_text for term in ["apply", "screening"]):
                boost += 0.2
            if any(term in path_text for term in ["cancel your asylum claim", "get a decision", "after your screening"]):
                boost -= 0.2

        if "right to rent" in query_text:
            if "right to rent" in path_text or "view and prove" in path_text:
                boost += 0.18
            if "prove your right to rent in england" in path_text:
                boost += 0.22
            if any(term in path_text for term in ["check someone's immigration status", "right to work", "employer"]):
                boost -= 0.18
        if "right to work" in query_text:
            if "prove your right to work" in path_text or "right to work" in path_text:
                boost += 0.24
            if any(term in path_text for term in ["right to rent", "transfer your visa", "replace your visa"]):
                boost -= 0.18

        if any(term in query_text for term in ["bno", "bn(o)", "british national overseas", "hong kong"]):
            if any(term in path_text for term in ["british national overseas", "bno", "bn(o)", "hong kong"]):
                boost += 0.18

        if any(term in query_text for term in ["dependant", "dependent", "partner or child"]):
            if any(term in path_text for term in ["dependant", "dependent", "partner", "child"]):
                boost += 0.16

        if any(term in query_text for term in ["priority service", "super priority", "faster decision"]):
            if any(term in path_text for term in ["priority service", "super priority", "faster decision"]):
                boost += 0.16
        if any(term in query_text for term in ["homes for ukraine", "ukraine scheme"]):
            if any(term in path_text for term in ["homes for ukraine", "ukraine sponsorship", "ukraine scheme"]):
                boost += 0.28
            if "apply for a visa under the ukraine sponsorship scheme" in path_text:
                boost += 0.28
            if "homes for ukraine" in query_text and "homes for ukraine" in path_text:
                boost += 0.16
            if any(term in path_text for term in ["family permit", "eu settlement scheme"]):
                boost -= 0.22
            if any(term in path_text for term in ["creative worker", "certificate of sponsorship"]):
                boost -= 0.22

        if any(term in query_text for term in ["bno", "bn(o)", "british national overseas", "hong kong"]):
            if any(term in path_text for term in ["british national (overseas)", "british national overseas", "bno"]):
                boost += 0.22
            if "who can apply" in path_text:
                boost += 0.18
            if any(term in path_text for term in ["tb test certificate", "documents you'll need to apply"]):
                boost -= 0.12

        if "graduate" in query_text and "graduate" in path_text:
            boost += 0.16

        if any(term in query_text for term in ["salary threshold", "going rate", "minimum salary"]):
            if any(term in path_text for term in ["salary", "going rate", "occupation code"]):
                boost += 0.16

        if any(term in query_text for term in ["fiance", "fiancee"]):
            if any(term in path_text for term in ["family visa", "partner", "fiance", "fiancee"]):
                boost += 0.14

        if self._is_negated_student_route_query(query_text):
            if any(term in path_text for term in ["student visa", "child student"]):
                boost -= 0.18
            if any(term in path_text for term in ["standard visitor", "visit to study", "permitted study"]):
                boost += 0.16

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
        if any(term in query_text for term in ["appeal", "deadline", "administrative review"]):
            if any(term in metadata for term in ["appeal", "deadline", "administrative review", "decision letter"]):
                boost += 0.16
            if "appeal against a visa or immigration decision" in metadata:
                boost += 0.18
            if any(term in query_text for term in ["visa application was refused", "visa refusal", "refused"]):
                if any(term in metadata for term in ["upper tribunal", "permission to appeal", "first-tier tribunal refuses"]):
                    boost -= 0.2
            if "appeal" in query_text and "reconsideration" in metadata and "reconsideration" not in query_text:
                boost -= 0.14
        if any(term in query_text for term in ["ilr", "indefinite leave", "settlement"]):
            if any(
                term in metadata
                for term in [
                    "ilr",
                    "indefinite leave",
                    "settlement",
                    "continuous residence",
                    "settle permanently",
                    "5 years",
                ]
            ):
                boost += 0.16
            if "skilled worker" in query_text and "eu settlement scheme" in metadata:
                boost -= 0.14
            if "skilled worker" in query_text and self._is_priority_service_metadata(metadata):
                boost -= 0.22
        if "eu settlement scheme" in query_text and "family permit" not in query_text:
            if "eu settlement scheme" in metadata or "eu, eea and swiss" in metadata:
                boost += 0.18
            if "apply to the eu settlement scheme" in metadata:
                boost += 0.14
            if "pre-settled status" in query_text and "settled status" in metadata:
                boost += 0.12
            if any(term in metadata for term in ["faster decision", "priority service", "super priority"]):
                boost -= 0.14
        if self._is_negated_student_route_query(query_text):
            if any(term in metadata for term in ["student visa", "child student"]):
                boost -= 0.16
            if any(term in metadata for term in ["standard visitor", "visit to study", "permitted study"]):
                boost += 0.16
        if any(term in query_text for term in ["ihs", "immigration health surcharge", "surcharge"]):
            if any(term in metadata for term in ["health surcharge", "surcharge", "ihs"]):
                boost += 0.16
            if "refund" in metadata and not any(term in query_text for term in ["refund", "refunded"]):
                boost -= 0.14
        if any(term in query_text for term in ["border control", "passport control", "arriving in the uk"]):
            if any(term in metadata for term in ["border control", "passport control", "entering the uk"]):
                boost += 0.16
        if any(term in query_text for term in ["medical treatment", "private medical", "medical reasons"]):
            if any(term in metadata for term in ["visit for medical reasons", "private medical treatment"]):
                boost += 0.18
        if "asylum" in query_text:
            if "asylum" in metadata or "seek protection" in metadata:
                boost += 0.14
            if "claim asylum in the uk" in metadata and any(term in metadata for term in ["apply", "screening"]):
                boost += 0.2
            if any(term in metadata for term in ["cancel your asylum claim", "get a decision", "after your screening"]):
                boost -= 0.2
        if "right to rent" in query_text:
            if "right to rent" in metadata or "view and prove" in metadata:
                boost += 0.16
            if "prove your right to rent in england" in metadata:
                boost += 0.22
            if any(
                term in metadata
                for term in [
                    "check someone's immigration status",
                    "use a different service to check",
                    "right to work",
                    "employer",
                ]
            ):
                boost -= 0.16
        if "right to work" in query_text:
            if "prove your right to work" in metadata or "right to work" in metadata:
                boost += 0.22
            if any(term in metadata for term in ["share code", "british passport", "irish passport", "current or expired"]):
                boost += 0.12
            if any(term in metadata for term in ["right to rent", "transfer your visa", "replace your visa"]):
                boost -= 0.18
        if any(term in query_text for term in ["bno", "bn(o)", "british national overseas", "hong kong"]):
            if any(term in metadata for term in ["british national overseas", "bno", "bn(o)", "hong kong"]):
                boost += 0.18
            if "who can apply" in metadata:
                boost += 0.18
            if any(term in metadata for term in ["tb test certificate", "documents you'll need to apply"]):
                boost -= 0.12
        if any(term in query_text for term in ["dependant", "dependent", "partner or child"]):
            if any(term in metadata for term in ["dependant", "dependent", "partner", "child"]):
                boost += 0.14
        if any(term in query_text for term in ["priority service", "super priority", "faster decision"]):
            if any(term in metadata for term in ["priority service", "super priority", "faster decision"]):
                boost += 0.14
        if any(term in query_text for term in ["homes for ukraine", "ukraine scheme"]):
            if any(term in metadata for term in ["homes for ukraine", "ukraine sponsorship", "ukraine scheme"]):
                boost += 0.28
            if "apply for a visa under the ukraine sponsorship scheme" in metadata:
                boost += 0.28
            if "homes for ukraine" in query_text and "homes for ukraine" in metadata:
                boost += 0.16
            if any(term in metadata for term in ["family permit", "eu settlement scheme"]):
                boost -= 0.22
            if any(term in metadata for term in ["creative worker", "certificate of sponsorship"]):
                boost -= 0.22
        if "ukraine permission extension" in query_text or "permission extension" in query_text:
            if "ukraine permission extension" in metadata:
                boost += 0.28
            if any(term in metadata for term in ["homes for ukraine", "ukraine sponsorship scheme", "family permit"]):
                boost -= 0.18
        if "graduate" in query_text and "graduate" in metadata:
            boost += 0.14
        if "right of abode" in query_text:
            if "right of abode" in metadata:
                boost += 0.22
            if any(term in metadata for term in ["british national overseas", "bno", "hong kong"]):
                boost -= 0.14
        if "family reunion" in query_text:
            if "family reunion" in metadata:
                boost += 0.24
            if "family visas: apply" in metadata and "family reunion" not in metadata:
                boost -= 0.12
        if "global talent" in query_text:
            if "global talent" in metadata:
                boost += 0.22
            if any(term in metadata for term in ["skilled worker", "certificate of sponsorship", "licensed sponsor"]):
                boost -= 0.16
        if any(term in query_text for term in ["salary threshold", "going rate", "minimum salary"]):
            if any(term in metadata for term in ["salary", "going rate", "occupation code"]):
                boost += 0.14
        if any(term in query_text for term in ["fiance", "fiancee"]):
            if any(term in metadata for term in ["family visa", "partner", "fiance", "fiancee"]):
                boost += 0.12
        return max(min(boost, 0.2), -0.16)

    def _passage_relevance_boost(self, *, query: str, content: str) -> float:
        if not content:
            return 0.0

        query_tokens = self._tokens(query)
        if not query_tokens:
            return 0.0

        content_text = content.lower()
        content_tokens = set(self._tokens(content_text))
        if not content_tokens:
            return 0.0

        query_token_set = set(query_tokens)
        overlap = len(query_token_set & content_tokens)
        overlap_boost = min((overlap / len(query_token_set)) * 0.18, 0.18)

        phrase_boost = 0.0
        for width in (3, 2):
            for index in range(0, max(len(query_tokens) - width + 1, 0)):
                phrase = " ".join(query_tokens[index : index + width])
                if phrase in content_text:
                    phrase_boost += 0.035 if width == 2 else 0.055

        return min(overlap_boost + phrase_boost, 0.26)

    def _tokens(self, value: str) -> list[str]:
        stopwords = {"what", "with", "visa", "the", "and", "for", "can", "need", "does", "apply"}
        tokens = re.findall(r"[a-z0-9]+", value.lower())
        return [token for token in tokens if len(token) >= 4 and token not in stopwords]

    def _is_negated_student_route_query(self, query: str) -> bool:
        return any(
            phrase in query
            for phrase in [
                "without applying for student visa",
                "without applying for a student visa",
                "instead of student visa",
                "instead of a student visa",
                "not student visa",
                "not a student visa",
            ]
        )

    def _is_priority_service_query(self, query: str) -> bool:
        return any(term in query for term in ["priority service", "super priority", "faster decision"])

    def _is_priority_service_metadata(self, value: str) -> bool:
        return any(
            term in value
            for term in [
                "priority service",
                "super priority",
                "faster decision",
                "processing time",
                "within 5 working days",
                "next working day",
            ]
        )
