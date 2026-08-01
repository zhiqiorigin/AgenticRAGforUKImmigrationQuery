from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any

from app.core.agent_v2.contracts import QueryPlan


@dataclass(frozen=True)
class EvidenceAdequacyResult:
    supported_ids: set[str] = field(default_factory=set)
    uncovered_point_ids: set[str] = field(default_factory=set)
    reasons: list[str] = field(default_factory=list)
    retry_namespace: str | None = None
    retry_route_id: str | None = None
    retry_query: str | None = None


class EvidenceAdequacyEvaluator:
    """CRAG-style deterministic gate for evidence that is topically close but not task-sufficient."""

    def evaluate(
        self,
        *,
        question: str,
        query_plan: QueryPlan,
        citations: list[Any],
    ) -> EvidenceAdequacyResult:
        if not citations:
            return EvidenceAdequacyResult(
                uncovered_point_ids={point.id for point in query_plan.answer_points},
                reasons=["no accepted evidence to evaluate"],
            )

        question_text = question.lower()
        supported_ids = {citation.source_id for citation in citations}
        uncovered: set[str] = set()
        reasons: list[str] = []
        retry_namespace = None
        retry_route_id = None
        retry_query = None

        checks = [
            self._check_fee_evidence_contains_fee_fact,
            self._check_border_control_documents,
            self._check_lost_passport_entry,
            self._check_dependant_partner,
            self._check_standard_visitor_overview,
            self._check_standard_visitor_business,
            self._check_family_visa_partner_income,
            self._check_family_visa_live_with_family,
            self._check_asylum_claim_dependants,
            self._check_child_student_work_during_term,
            self._check_student_work_during_term,
            self._check_bno_settlement,
            self._check_right_of_abode,
        ]
        for check in checks:
            result = check(question_text=question_text, query_plan=query_plan, citations=citations)
            if result is None:
                continue
            supported_ids &= result.supported_ids
            uncovered.update(result.uncovered_point_ids)
            reasons.extend(result.reasons)
            retry_namespace = retry_namespace or result.retry_namespace
            retry_route_id = retry_route_id or result.retry_route_id
            retry_query = retry_query or result.retry_query

        return EvidenceAdequacyResult(
            supported_ids=supported_ids,
            uncovered_point_ids=uncovered,
            reasons=reasons,
            retry_namespace=retry_namespace,
            retry_route_id=retry_route_id,
            retry_query=retry_query,
        )

    def _check_fee_evidence_contains_fee_fact(
        self,
        *,
        question_text: str,
        query_plan: QueryPlan,
        citations: list[Any],
    ) -> EvidenceAdequacyResult | None:
        if query_plan.intent != "fees":
            return None
        if any(term in question_text for term in ["minimum income", "income requirement", "financial requirement"]):
            return None
        supported = {
            citation.source_id
            for citation in citations
            if self._contains_fee_fact(self._citation_text(citation))
        }
        if supported:
            return EvidenceAdequacyResult(supported_ids=supported)
        route_words = (query_plan.route_id or "").replace("-", " ")
        retry_query = (
            f"{route_words} fees and how long it takes cost application fee"
            if route_words
            else f"{question_text} fee cost how much"
        )
        return EvidenceAdequacyResult(
            supported_ids=set(),
            uncovered_point_ids={point.id for point in query_plan.answer_points},
            reasons=["accepted fee evidence did not contain a price or free/no-fee statement"],
            retry_namespace=query_plan.category,
            retry_route_id=self._tool_route_id(query_plan.route_id),
            retry_query=retry_query,
        )

    def _check_border_control_documents(
        self,
        *,
        question_text: str,
        query_plan: QueryPlan,
        citations: list[Any],
    ) -> EvidenceAdequacyResult | None:
        if not (
            any(term in question_text for term in ["border control", "passport control"])
            and any(term in question_text for term in ["document", "documents", "ready", "passport", "identity"])
        ):
            return None
        supported = {
            citation.source_id
            for citation in citations
            if self._has_any(
                self._citation_text(citation),
                ["/uk-border-control", "at border control", "passport or identity document", "visa if you need one"],
            )
            and not self._has_any(self._citation_text(citation), ["direct airside transit", "not going through border control"])
        }
        if supported:
            return EvidenceAdequacyResult(supported_ids=supported)
        return EvidenceAdequacyResult(
            supported_ids=set(),
            uncovered_point_ids={point.id for point in query_plan.answer_points},
            reasons=["accepted evidence describes transit or adjacent travel pages, not documents at UK border control"],
            retry_namespace="arriving-in-the-uk",
            retry_route_id="uk-border-control",
            retry_query="UK border control documents passport identity document visa if needed at border control",
        )

    def _check_lost_passport_entry(
        self,
        *,
        question_text: str,
        query_plan: QueryPlan,
        citations: list[Any],
    ) -> EvidenceAdequacyResult | None:
        if not ("lost" in question_text and "passport" in question_text and any(term in question_text for term in ["enter", "travel"])):
            return None
        supported = {
            citation.source_id
            for citation in citations
            if (
                self._has_any(self._citation_text(citation), ["/uk-border-control", "entering the uk"])
                and self._has_any(
                    self._citation_text(citation),
                    ["passport or identity document", "passport or travel document", "valid passport"],
                )
            )
            and not self._has_any(
                self._citation_text(citation),
                ["direct airside transit", "not going through border control", "right to work", "share code"],
            )
        }
        if supported:
            return EvidenceAdequacyResult(supported_ids=supported)
        return EvidenceAdequacyResult(
            supported_ids=set(),
            uncovered_point_ids={point.id for point in query_plan.answer_points},
            reasons=["accepted evidence is about replacing a visa or right-to-work proof, not entry after losing a passport"],
            retry_namespace="arriving-in-the-uk",
            retry_route_id="uk-border-control",
            retry_query="UK border control lost passport before travel passport travel document carrier may not let you travel",
        )

    def _check_dependant_partner(
        self,
        *,
        question_text: str,
        query_plan: QueryPlan,
        citations: list[Any],
    ) -> EvidenceAdequacyResult | None:
        if not (
            query_plan.route_id == "skilled-worker-visa"
            and any(term in question_text for term in ["partner", "dependant", "dependent"])
        ):
            return None
        supported = {
            citation.source_id
            for citation in citations
            if self._has_any(self._citation_text(citation), ["/skilled-worker-visa/your-partner-and-children"])
            and self._has_any(self._citation_text(citation), ["partner", "dependant", "dependent"])
            and not self._has_any(self._citation_text(citation), ["children born in the uk"])
        }
        if supported:
            return EvidenceAdequacyResult(supported_ids=supported)
        return EvidenceAdequacyResult(
            supported_ids=set(),
            uncovered_point_ids={point.id for point in query_plan.answer_points},
            reasons=["accepted Skilled Worker evidence does not directly cover partner or dependant eligibility"],
            retry_namespace="work-visas",
            retry_route_id="skilled-worker-visa",
            retry_query="Skilled Worker visa your partner and children dependant partner eligibility apply",
        )

    def _check_standard_visitor_overview(
        self,
        *,
        question_text: str,
        query_plan: QueryPlan,
        citations: list[Any],
    ) -> EvidenceAdequacyResult | None:
        if not (
            query_plan.route_id == "standard-visitor"
            and any(term in question_text for term in ["holiday", "tourism", "tourist", "see friends", "visit friends", "see family"])
        ):
            return None
        supported = {
            citation.source_id
            for citation in citations
            if self._has_any(self._citation_text(citation), ["https://www.gov.uk/standard-visitor"])
            and not self._has_any(
                self._citation_text(citation),
                [
                    "/standard-visitor/if-youre-under-18",
                    "/standard-visitor/visit-for-medical-reasons",
                    "/standard-visitor/visit-on-business",
                    "/standard-visitor/paid-engagement-event",
                    "/standard-visitor/apply-standard-visitor-visa",
                ],
            )
            and self._has_any(self._citation_text(citation), ["tourism", "family or friends", "up to 6 months"])
        }
        if supported:
            return EvidenceAdequacyResult(supported_ids=supported)
        return EvidenceAdequacyResult(
            supported_ids=set(),
            uncovered_point_ids={point.id for point in query_plan.answer_points},
            reasons=["accepted Standard Visitor evidence is adjacent child, medical, business or application guidance, not the overview purpose page"],
            retry_namespace="tourist-short-stay-visas",
            retry_route_id="standard-visitor",
            retry_query="Standard Visitor visa overview tourism holiday family or friends up to 6 months",
        )

    def _check_standard_visitor_business(
        self,
        *,
        question_text: str,
        query_plan: QueryPlan,
        citations: list[Any],
    ) -> EvidenceAdequacyResult | None:
        if not (
            query_plan.route_id == "standard-visitor"
            and "business" in question_text
            and any(term in question_text for term in ["meeting", "conference", "activity", "activities"])
        ):
            return None
        supported = {
            citation.source_id
            for citation in citations
            if self._has_any(
                self._citation_text(citation),
                ["/standard-visitor/visit-on-business", "visit on business", "business activities"],
            )
            and not self._has_any(
                self._citation_text(citation),
                ["paid engagement", "qualified lawyers", "lecturers"],
            )
        }
        if supported:
            return EvidenceAdequacyResult(supported_ids=supported)
        return EvidenceAdequacyResult(
            supported_ids=set(),
            uncovered_point_ids={point.id for point in query_plan.answer_points},
            reasons=["accepted Standard Visitor evidence is about paid engagements, not ordinary business meetings"],
            retry_namespace="tourist-short-stay-visas",
            retry_route_id="standard-visitor",
            retry_query="Standard Visitor visa visit on business meetings permitted business activities",
        )

    def _check_family_visa_partner_income(
        self,
        *,
        question_text: str,
        query_plan: QueryPlan,
        citations: list[Any],
    ) -> EvidenceAdequacyResult | None:
        if not (
            query_plan.route_id == "uk-family-visa"
            and any(term in question_text for term in ["minimum income", "income requirement", "financial requirement", "normally require"])
        ):
            return None
        supported = {
            citation.source_id
            for citation in citations
            if self._has_any(
                self._citation_text(citation),
                ["/uk-family-visa/proof-income-partner", "financial requirements", "minimum income requirement"],
            )
            and self._has_any(self._citation_text(citation), ["29,000", "29000", "partner"])
        }
        if supported:
            return EvidenceAdequacyResult(supported_ids=supported)
        return EvidenceAdequacyResult(
            supported_ids=set(),
            uncovered_point_ids={point.id for point in query_plan.answer_points},
            reasons=["accepted Family visa evidence is adjacent partner, child or fee guidance, not partner financial requirements"],
            retry_namespace="family-visas",
            retry_route_id="uk-family-visa",
            retry_query="Family visa financial requirements applying as a partner or spouse minimum income 29000",
        )

    def _check_family_visa_live_with_family(
        self,
        *,
        question_text: str,
        query_plan: QueryPlan,
        citations: list[Any],
    ) -> EvidenceAdequacyResult | None:
        if not (
            query_plan.route_id == "uk-family-visa"
            and any(term in question_text for term in ["more than 6 months", "live with", "spouse", "partner"])
        ):
            return None
        supported = {
            citation.source_id
            for citation in citations
            if self._has_any(self._citation_text(citation), ["https://www.gov.uk/uk-family-visa"])
            and not self._has_any(
                self._citation_text(citation),
                ["/uk-family-visa/partner-spouse", "/uk-family-visa/parent", "/uk-family-visa/child"],
            )
            and self._has_any(self._citation_text(citation), ["live with", "more than 6 months", "partner or spouse"])
        }
        if supported:
            return EvidenceAdequacyResult(supported_ids=supported)
        return EvidenceAdequacyResult(
            supported_ids=set(),
            uncovered_point_ids={point.id for point in query_plan.answer_points},
            reasons=["accepted Family visa evidence is route-specific partner or parent guidance, not the overview showing family visa is for living with family more than 6 months"],
            retry_namespace="family-visas",
            retry_route_id="uk-family-visa",
            retry_query="Family visas apply extend or switch overview live with spouse partner in the UK for more than 6 months",
        )

    def _check_asylum_claim_dependants(
        self,
        *,
        question_text: str,
        query_plan: QueryPlan,
        citations: list[Any],
    ) -> EvidenceAdequacyResult | None:
        if not (
            query_plan.route_id == "claim-asylum"
            and any(term in question_text for term in ["partner", "children", "dependant", "dependent"])
        ):
            return None
        supported = {
            citation.source_id
            for citation in citations
            if self._has_any(self._citation_text(citation), ["/claim-asylum/eligibility", "dependants"])
            and self._has_any(self._citation_text(citation), ["partner", "children", "under 18"])
            and not self._has_any(self._citation_text(citation), ["/asylum-support"])
        }
        if supported:
            return EvidenceAdequacyResult(supported_ids=supported)
        return EvidenceAdequacyResult(
            supported_ids=set(),
            uncovered_point_ids={point.id for point in query_plan.answer_points},
            reasons=["accepted asylum evidence is about asylum support, not including partner and children in an asylum claim"],
            retry_namespace="asylum",
            retry_route_id="claim-asylum",
            retry_query="Claim asylum in the UK eligibility partner children dependants included in application",
        )

    def _check_child_student_work_during_term(
        self,
        *,
        question_text: str,
        query_plan: QueryPlan,
        citations: list[Any],
    ) -> EvidenceAdequacyResult | None:
        if not (
            query_plan.route_id == "child-study-visa"
            and "work" in question_text
            and any(term in question_text for term in ["term", "term time", "during term", "full time", "full-time"])
        ):
            return None
        supported = {
            citation.source_id
            for citation in citations
            if self._has_any(self._citation_text(citation), ["/child-study-visa"])
            and self._has_any(
                self._citation_text(citation),
                ["what you can and cannot do", "10 hours", "part-time during term", "term time"],
            )
            and not self._has_any(
                self._citation_text(citation),
                ["/child-study-visa/money", "/child-study-visa/switch-to-this-visa", "/child-study-visa/where-youll-live"],
            )
        }
        if supported:
            return EvidenceAdequacyResult(supported_ids=supported)
        return EvidenceAdequacyResult(
            supported_ids=set(),
            uncovered_point_ids={point.id for point in query_plan.answer_points},
            reasons=["accepted Child Student evidence is about money, switching or accommodation, not work limits during term time"],
            retry_namespace="student-visas",
            retry_route_id="child-study-visa",
            retry_query="Child Student visa what you can and cannot do work part-time during term up to 10 hours full-time vacations",
        )

    def _check_student_work_during_term(
        self,
        *,
        question_text: str,
        query_plan: QueryPlan,
        citations: list[Any],
    ) -> EvidenceAdequacyResult | None:
        if not (
            query_plan.route_id in {"student-visas", "student-visa"}
            and "work" in question_text
            and any(term in question_text for term in ["term", "term time", "during term"])
        ):
            return None
        supported = {
            citation.source_id
            for citation in citations
            if self._has_any(self._citation_text(citation), ["/student-visa"])
            and self._has_any(
                self._citation_text(citation),
                ["what you can and cannot do", "term-time", "term time", "work"],
            )
            and not self._has_any(
                self._citation_text(citation),
                ["/child-study-visa", "/student-visa/family-members", "/student-visa/extend-your-visa"],
            )
        }
        if supported:
            return EvidenceAdequacyResult(supported_ids=supported)
        return EvidenceAdequacyResult(
            supported_ids=set(),
            uncovered_point_ids={point.id for point in query_plan.answer_points},
            reasons=["accepted evidence is about adjacent Student route sections, not Student visa work during term time"],
            retry_namespace="student-visas",
            retry_route_id="student-visa",
            retry_query="Student visa what you can and cannot do work during term time",
        )

    def _check_bno_settlement(
        self,
        *,
        question_text: str,
        query_plan: QueryPlan,
        citations: list[Any],
    ) -> EvidenceAdequacyResult | None:
        if not (
            query_plan.route_id == "british-national-overseas-bno-visa"
            and any(term in question_text for term in ["settlement", "settle"])
            and "5 years" in question_text
        ):
            return None
        supported = {
            citation.source_id
            for citation in citations
            if self._has_any(
                self._citation_text(citation),
                ["/british-national-overseas-bno-visa/settle-in-the-uk", "settle in the uk"],
            )
            and self._has_any(self._citation_text(citation), ["5 years", "settlement", "settle"])
            and not self._has_any(self._citation_text(citation), ["welcome programme"])
        }
        if supported:
            return EvidenceAdequacyResult(supported_ids=supported)
        return EvidenceAdequacyResult(
            supported_ids=set(),
            uncovered_point_ids={point.id for point in query_plan.answer_points},
            reasons=["accepted BNO evidence is overview or welcome-programme context, not settlement after 5 years"],
            retry_namespace="commonwealth-british-nationals-overseas",
            retry_route_id="british-national-overseas-bno-visa",
            retry_query="British National Overseas visa settle in the UK after 5 years settlement",
        )

    def _check_right_of_abode(
        self,
        *,
        question_text: str,
        query_plan: QueryPlan,
        citations: list[Any],
    ) -> EvidenceAdequacyResult | None:
        if "right of abode" not in question_text:
            return None
        supported = {
            citation.source_id
            for citation in citations
            if self._has_any(self._citation_text(citation), ["/right-of-abode", "right of abode"])
            and self._has_any(self._citation_text(citation), ["certificate of entitlement", "live or work in the uk", "right of abode"])
        }
        if supported:
            return EvidenceAdequacyResult(supported_ids=supported)
        return EvidenceAdequacyResult(
            supported_ids=set(),
            uncovered_point_ids={point.id for point in query_plan.answer_points},
            reasons=["accepted evidence is about adjacent British nationality routes, not right of abode"],
            retry_namespace="commonwealth-british-nationals-overseas",
            retry_route_id="right-of-abode",
            retry_query="Right of abode certificate of entitlement live or work in the UK Commonwealth citizen",
        )

    def _citation_text(self, citation: Any) -> str:
        return " ".join(
            part
            for part in [
                getattr(citation, "title", ""),
                getattr(citation, "url", ""),
                getattr(citation, "section_title", ""),
                getattr(citation, "snippet", ""),
                getattr(citation, "content", ""),
                " ".join(getattr(citation, "section_path", []) or []),
            ]
            if part
        ).lower()

    def _has_any(self, text: str, markers: list[str]) -> bool:
        normalized = re.sub(r"\s+", " ", text)
        return any(marker in normalized for marker in markers)

    def _contains_fee_fact(self, text: str) -> bool:
        normalized = text.replace(chr(0x62E2), chr(163))
        return bool(
            re.search(r"(?:£|gbp)\s*[0-9][0-9,]*", normalized, flags=re.IGNORECASE)
            or re.search(
                r"\b(?:free to apply|free application|no fee|there is no fee|without paying a fee)\b",
                normalized,
                flags=re.IGNORECASE,
            )
        )

    def _tool_route_id(self, route_id: str | None) -> str | None:
        if route_id == "student-visa/family-members":
            return "student-visa"
        return route_id
