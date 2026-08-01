from __future__ import annotations

import re

from app.core.agent_v2.contracts import AnswerPoint, RetrievalBundle


class RetryRetrievalPlanner:
    """Build a non-duplicate targeted retrieval query for an evidence gap."""

    def build_retry_query(
        self,
        *,
        question: str,
        bundle: RetrievalBundle,
        point: AnswerPoint | None,
    ) -> str:
        previous_queries = self._previous_queries(bundle)
        candidates = self._candidate_queries(question=question, bundle=bundle, point=point)
        for candidate in candidates:
            if candidate and self._normalize(candidate) not in previous_queries:
                return candidate
        fallback = " ".join(
            part
            for part in [
                self._route_label(bundle),
                self._clean_requirement(point.text if point else question),
                self._section_label(point.kind if point else None),
                "GOV.UK guidance",
            ]
            if part
        )
        return fallback

    def _candidate_queries(
        self,
        *,
        question: str,
        bundle: RetrievalBundle,
        point: AnswerPoint | None,
    ) -> list[str]:
        normalized = question.lower()
        route_id = bundle.retrieval_plan.route_id or bundle.query_plan.route_id
        requirement = self._clean_requirement(point.text if point else question)
        section = point.kind if point else None
        route_label = self._route_label(bundle)

        if any(term in normalized for term in ["border control", "passport control"]) and any(
            term in normalized for term in ["document", "documents", "passport", "identity"]
        ):
            return [
                "UK border control documents passport identity document visa if needed at border control",
                "Entering the UK at border control passport identity document visa needed",
                f"{route_label} {requirement} {self._section_label(section)}",
            ]
        if "lost" in normalized and "passport" in normalized and any(term in normalized for term in ["enter", "travel"]):
            return [
                "UK border control lost passport before travel passport travel document carrier may not let you travel",
                "Entering the UK passport travel document carrier may not let you travel",
                f"{route_label} {requirement} {self._section_label(section)}",
            ]
        if "right of abode" in normalized:
            return [
                "Right of abode certificate of entitlement live or work in the UK Commonwealth citizen",
                "Right of abode prove you have right of abode certificate of entitlement",
                f"{route_label} {requirement} {self._section_label(section)}",
            ]
        if route_id == "skilled-worker-visa" and "switch" in normalized and any(
            marker in normalized for marker in ["visitor", "visit visa", "standard visitor"]
        ):
            return [
                "Skilled Worker visa switch to this visa visit visa cannot apply inside the UK",
                "Skilled Worker visa switch to this visa who cannot apply from inside the UK",
                f"{route_label} {requirement} {self._section_label(section)}",
            ]
        if route_id == "skilled-worker-visa" and any(
            marker in normalized for marker in ["sponsor", "certificate of sponsorship", "job offer"]
        ):
            return [
                "Skilled Worker visa eligibility approved UK employer certificate of sponsorship",
                "Skilled Worker visa documents certificate of sponsorship reference number",
                f"{route_label} {requirement} {self._section_label(section)}",
            ]
        if route_id == "skilled-worker-visa" and any(
            marker in normalized for marker in ["partner", "dependant", "dependent", "children"]
        ):
            return [
                "Skilled Worker visa your partner and children dependants eligibility",
                "Skilled Worker visa dependant partner children apply join stay in the UK",
                f"{route_label} {requirement} {self._section_label(section)}",
            ]
        if route_id == "healthcare-immigration-application" or "health surcharge" in normalized or "ihs" in normalized:
            return [
                "Pay for UK healthcare immigration health surcharge how much students per year",
                "Immigration health surcharge how much pay student visa per year",
                f"{route_label} {requirement} {self._section_label(section)}",
            ]
        if route_id == "immigration-asylum-tribunal" or "appeal" in normalized:
            return [
                "Appeal against a visa or immigration decision decision letter right to appeal",
                "Immigration appeal decision letter whether you can appeal First-tier Tribunal",
                f"{route_label} {requirement} {self._section_label(section)}",
            ]
        if route_id == "ask-for-a-visa-administrative-review" or "administrative review" in normalized:
            return [
                "Ask for a visa administrative review refusal case working error",
                "Administrative review visa refusal decision case working error",
                f"{route_label} {requirement} {self._section_label(section)}",
            ]

        return [
            f"{route_label} {requirement} {self._section_label(section)}",
            f"{route_label} {self._section_label(section)} {question}",
            f"{requirement} {route_label} GOV.UK",
        ]

    def _previous_queries(self, bundle: RetrievalBundle) -> set[str]:
        queries = [*bundle.retrieval_plan.semantic_queries, *bundle.retrieval_plan.lexical_queries]
        queries.extend(trace.query for trace in bundle.tool_calls if trace.query)
        queries.extend(target.query for target in bundle.retrieval_plan.targets)
        return {self._normalize(query) for query in queries if query}

    def _route_label(self, bundle: RetrievalBundle) -> str:
        route = bundle.retrieval_plan.route_id or bundle.query_plan.route_id or bundle.retrieval_plan.primary_namespace
        return (route or "").replace("-", " ")

    def _section_label(self, section: str | None) -> str:
        labels = {
            "documents": "documents you must provide",
            "eligibility": "eligibility requirements",
            "fees": "fees cost how much",
            "deadline": "when to apply timing",
            "exception": "exceptions who cannot apply",
            "next_step": "next steps how to apply",
        }
        return labels.get(section or "", "")

    def _clean_requirement(self, value: str) -> str:
        cleaned = re.sub(r"^[A-Za-z ]+ requested by the user:\s*", "", value).strip()
        cleaned = re.sub(r"^[A-Za-z ]+ requirement:\s*", "", cleaned).strip()
        return cleaned or value

    def _normalize(self, value: str) -> str:
        return " ".join(re.findall(r"[a-z0-9]+", value.lower()))
