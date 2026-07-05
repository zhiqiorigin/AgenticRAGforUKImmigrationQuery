"""Query-aware evidence filtering for standard RAG answers."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.retrieval.service import RetrievalResult
from app.core.retrieval.support_registry import RouteIntentSupportRegistry


@dataclass(frozen=True)
class RAGEvidenceGuardResult:
    results: list[RetrievalResult]
    hint: str | None = None


class RAGEvidenceGuard:
    """Keeps standard RAG context close to the user's route and intent.

    The retriever should remain recall-oriented. This guard runs after retrieval
    and before answer generation, where noisy neighbouring GOV.UK pages can
    cause unsupported claims.
    """

    def __init__(self, support_registry: RouteIntentSupportRegistry | None = None):
        self.support_registry = support_registry or RouteIntentSupportRegistry()

    def filter(self, *, question: str, results: list[RetrievalResult]) -> RAGEvidenceGuardResult:
        if not results:
            return RAGEvidenceGuardResult(results=[])

        profile = self._profile(question)
        if profile is None:
            return RAGEvidenceGuardResult(results=results)

        scored = [
            (
                self._support_score(profile, result),
                self.support_registry.classify(
                    category=result.category,
                    question=question,
                    answer_point=question,
                    citation=result,
                ),
                result,
            )
            for result in results
        ]
        positive = [
            (score, result)
            for score, status, result in scored
            if score > 0 and (status == "supported" or (score >= 2 and status == "irrelevant"))
        ]
        strong_negative_count = sum(
            1
            for score, status, _ in scored
            if score <= -2 or status in {"adjacent", "conflicting"}
        )

        if positive:
            positive.sort(key=lambda item: (item[0], item[1].score), reverse=True)
            filtered = [result for _, result in positive]
            hint = self._grounding_hint(profile, has_direct_support=True, strong_negative_count=strong_negative_count)
            return RAGEvidenceGuardResult(results=filtered, hint=hint)

        hint = self._grounding_hint(profile, has_direct_support=False, strong_negative_count=strong_negative_count)
        return RAGEvidenceGuardResult(results=[], hint=hint)

    def _profile(self, question: str) -> str | None:
        q = question.lower()
        if "family visa" in q and any(term in q for term in ["cost", "fee", "fees", "how much"]):
            if any(term in q for term in ["spouse", "partner", "parent", "child"]) and any(
                term in q for term in ["outside the uk", "inside the uk", "from outside", "in the uk"]
            ):
                return "family_fee_specific"
            return "family_fee_ambiguous"
        if "student visa" in q and any(term in q for term in ["document", "documents", "cas"]):
            return "student_documents"
        if (
            "standard visitor" in q
            and "not standard visitor" not in q
            and "not a standard visitor" not in q
            and any(term in q for term in ["study", "course", "student visa"])
        ):
            return "standard_visitor_study"
        if "skilled worker" in q and any(term in q for term in ["document", "documents", "certificate of sponsorship"]):
            return "skilled_worker_documents"
        if "seasonal worker" in q and any(term in q for term in ["horticulture", "what can i do", "work"]):
            return "seasonal_worker_horticulture"
        if "claim asylum" in q or ("asylum" in q and "in the uk" in q):
            return "claim_asylum"
        if "right to rent" in q:
            return "right_to_rent"
        if "appeal" in q and any(term in q for term in ["refused", "refusal", "visa application", "decision letter"]):
            return "appeal_refusal"
        if "homes for ukraine" in q or ("ukrainian" in q and "come to the uk" in q):
            return "homes_for_ukraine"
        if "ukraine permission extension" in q or "permission extension" in q:
            return "ukraine_permission_extension"
        if any(term in q for term in ["bno", "bn(o)", "british national overseas", "hong kong"]):
            return "bno_eligibility"
        if "right of abode" in q:
            return "right_of_abode"
        if "family reunion" in q and any(term in q for term in ["refugee", "asylum"]):
            return "refugee_family_reunion"
        if "global talent" in q:
            return "global_talent"
        if any(term in q for term in ["ihs", "immigration health surcharge", "health surcharge"]):
            return "ihs_cost"
        if any(term in q for term in ["border control", "passport control"]) and any(
            term in q for term in ["document", "documents", "ready", "show"]
        ):
            return "border_documents"
        if "skilled worker" in q and any(term in q for term in ["ilr", "indefinite leave", "settlement", "settle"]):
            return "skilled_worker_ilr"
        return None

    def _support_score(self, profile: str, result: RetrievalResult) -> int:
        text = self._evidence_text(result)
        score = 0

        if profile == "family_fee_specific":
            score += self._points(
                text,
                ["family visas: apply", "fees", "cost if joining your partner, parent or child", "apply outside the uk", "apply in the uk"],
                2,
            )
            score -= self._points(
                text,
                ["adult who needs to be looked after", "adult-dependent-relative", "healthcare surcharge", "fee waiver"],
                3,
            )
        elif profile == "family_fee_ambiguous":
            score += self._points(text, ["family visas: apply", "fees", "how much it costs depends on who you’re joining"], 2)
            score += self._points(text, ["cost if joining your partner, parent or child", "apply outside the uk", "apply in the uk"], 1)
            score -= self._points(
                text,
                [
                    "adult who needs to be looked after",
                    "adult-dependent-relative",
                    "healthcare surcharge",
                    "bno visa",
                    "religious worker",
                ],
                3,
            )
        elif profile == "standard_visitor_study":
            score += self._points(text, ["standard visitor", "visit to study", "permitted study", "up to 6 months"], 2)
            score -= self._points(text, ["student visa", "child student"], 2)
        elif profile == "student_documents":
            score += self._points(
                text,
                ["student visa", "documents you must provide", "confirmation of acceptance for studies", "cas", "passport"],
                2,
            )
            score -= self._points(text, ["standard visitor", "visit to study", "seasonal worker", "skilled worker"], 3)
        elif profile == "skilled_worker_documents":
            score += self._points(
                text,
                ["skilled worker visa", "documents you must provide", "certificate of sponsorship", "passport"],
                2,
            )
            score -= self._points(text, ["seasonal worker", "temporary work", "horticulture", "student visa"], 3)
        elif profile == "seasonal_worker_horticulture":
            score += self._points(
                text,
                ["seasonal worker visa", "horticulture", "what you can and cannot do", "temporary work"],
                2,
            )
            score -= self._points(text, ["skilled worker", "certificate of sponsorship", "going rate", "salary"], 3)
        elif profile == "claim_asylum":
            score += self._points(
                text,
                ["claim asylum in the uk", "claim asylum", "screening", "as soon as possible", "unsafe for you to return"],
                2,
            )
            score -= self._points(text, ["cancel your asylum claim", "refused asylum", "get a decision"], 3)
            if any(marker in text for marker in ["cancel your asylum claim", "refused asylum"]):
                score -= 3
        elif profile == "right_to_rent":
            score += self._points(
                text,
                [
                    "prove your right to rent",
                    "prove your right to rent in england",
                    "right to rent",
                    "landlord",
                ],
                2,
            )
            if "share code" in text and any(marker in text for marker in ["right to rent", "landlord"]):
                score += 1
            if "prove your immigration status" in text and "right to rent" not in text:
                score -= 2
            score -= self._points(
                text,
                [
                    "right to work",
                    "employer",
                    "travel with your evisa",
                    "check someone's immigration status",
                    "check someone else's immigration status",
                ],
                3,
            )
            if "use a different service to check" in text and "right to rent" in text:
                score -= 4
        elif profile == "appeal_refusal":
            score += self._points(text, ["appeal against a visa or immigration decision", "decision letter"], 3)
            score += self._points(text, ["how long you have to appeal", "appeal a decision by post or email"], 2)
            score -= self._points(
                text,
                [
                    "find an immigration adviser",
                    "complain about an adviser",
                    "hiring an adviser",
                    "upper tribunal",
                    "first-tier tribunal refuses",
                    "refused permission to appeal",
                    "permission to appeal",
                ],
                3,
            )
        elif profile == "homes_for_ukraine":
            if any(
                marker in text
                for marker in [
                    "homes for ukraine",
                    "ukraine sponsorship scheme",
                    "apply for a visa under the ukraine sponsorship scheme",
                    "ukrainian",
                ]
            ):
                score += self._points(
                    text,
                    [
                        "homes for ukraine",
                        "ukraine sponsorship scheme",
                        "apply for a visa under the ukraine sponsorship scheme",
                        "ukrainian",
                        "apply to come to the uk",
                    ],
                    3,
                )
                score += self._points(text, ["sponsor", "permission"], 1)
            score -= self._points(
                text,
                [
                    "creative worker",
                    "certificate of sponsorship",
                    "international agreement visa",
                    "religious worker visa",
                    "charity worker visa",
                    "seasonal worker visa",
                    "secondment worker visa",
                    "global business mobility",
                    "licensed sponsor",
                    "permission extension",
                    "extend your stay",
                    "eu settlement scheme family permit",
                    "family permit",
                    "british national overseas",
                    "bno visa",
                ],
                3,
            )
        elif profile == "ukraine_permission_extension":
            score += self._points(
                text,
                ["ukraine permission extension", "permission extension scheme", "permission to stay in the uk"],
                3,
            )
            score += self._points(text, ["ukrainian", "eligible", "apply"], 1)
            score -= self._points(text, ["homes for ukraine", "ukraine sponsorship scheme", "family permit"], 3)
        elif profile == "bno_eligibility":
            score += self._points(
                text,
                ["british national (overseas) visa", "british national overseas visa", "who can apply", "hong kong"],
                3,
            )
            score += self._points(text, ["18 or older", "permanent home", "child of a british national"], 2)
            score -= self._points(
                text,
                ["tb test certificate", "documents you'll need to apply", "documents you", "passport"],
                2,
            )
        elif profile == "right_of_abode":
            score += self._points(
                text,
                ["right of abode", "certificate of entitlement", "commonwealth citizen"],
                3,
            )
            score -= self._points(
                text,
                ["british national overseas visa", "hong kong", "bno visa", "documents you'll need to apply"],
                2,
            )
        elif profile == "refugee_family_reunion":
            score += self._points(
                text,
                ["family reunion", "refugee", "humanitarian protection", "partner", "child"],
                2,
            )
            score -= self._points(
                text,
                ["adult coming to be cared for", "uk family visa", "financial requirement"],
                2,
            )
        elif profile == "global_talent":
            score += self._points(
                text,
                ["global talent", "endorsement", "endorsing body", "without a job offer"],
                3,
            )
            score -= self._points(
                text,
                ["skilled worker", "certificate of sponsorship", "licensed sponsor", "job offer from a uk employer"],
                2,
            )
        elif profile == "ihs_cost":
            score += self._points(
                text,
                ["immigration health surcharge", "pay for uk healthcare", "healthcare surcharge", "per year"],
                2,
            )
            score -= self._points(
                text,
                ["refund", "appeal or ask for an administrative review", "not paid within 6 weeks"],
                2,
            )
        elif profile == "border_documents":
            score += self._points(text, ["entering the uk", "border control", "passport", "identity document", "visa"], 2)
            score -= self._points(text, ["right to work", "student visa", "standard visitor documents"], 2)
        elif profile == "skilled_worker_ilr":
            score += self._points(
                text,
                ["indefinite leave to remain if you have a skilled worker visa", "skilled worker", "5 years"],
                2,
            )
            score -= self._points(
                text,
                ["priority service", "super priority", "faster decision", "family visa", "eu settlement scheme"],
                2,
            )

        return score

    def _grounding_hint(self, profile: str, *, has_direct_support: bool, strong_negative_count: int) -> str:
        if profile == "family_fee_ambiguous":
            return (
                "Evidence guard: the family visa fee depends on who the user is joining and whether they apply "
                "inside or outside the UK. Ask one concise clarification question for those facts. Do not start "
                "with a no-evidence refusal, and do not choose a fee row yet."
            )
        if not has_direct_support:
            return (
                "Evidence guard: the retrieved GOV.UK context does not contain direct support for this "
                "specific question. Do not answer from adjacent immigration topics; say the available "
                "GOV.UK evidence is not enough to answer reliably."
            )
        warning = (
            " Ignore retrieved snippets from adjacent topics that do not directly answer this question."
            if strong_negative_count
            else ""
        )
        return (
            "Evidence guard: answer only from the retained GOV.UK snippets that directly support "
            f"this question.{warning}"
        )

    def _evidence_text(self, result: RetrievalResult) -> str:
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
                result.content,
            ]
            if part
        ).lower()

    def _points(self, text: str, markers: list[str], value: int) -> int:
        return sum(value for marker in markers if marker in text)
