from __future__ import annotations

import re
from typing import Any


def extract_user_facts(question: str, category: str | None) -> dict[str, Any]:
    normalized = question.lower()
    facts: dict[str, Any] = {}

    application_location = _extract_application_location(normalized)
    if application_location:
        facts["application_location"] = application_location

    if _has_any(normalized, ["immigration health surcharge", "ihs", "health surcharge"]):
        facts["fee_kind"] = "health_surcharge"
    elif _has_any(normalized, ["maintenance", "financial requirement", "money", "funds", "support yourself"]):
        facts["fee_kind"] = "funds_requirement"
    elif _has_any(normalized, ["application fee", "visa fee", "visa cost", "cost", "fee", "fees", "how much"]):
        facts["fee_kind"] = "application_fee"

    if category == "family-visas":
        _add_if_present(facts, "relationship", _extract_family_relationship(normalized))
        _add_if_present(facts, "sponsor_status", _extract_sponsor_status(normalized))
        if _asks_family_general_rule(normalized):
            facts["asks_general_rule"] = True
    elif category == "work-visas":
        if _has_any(normalized, ["graduate visa", "graduate route"]):
            facts["work_route"] = "graduate"
        if _has_any(normalized, ["skilled worker"]):
            facts["work_route"] = "skilled_worker"
        if _has_any(normalized, ["partner", "dependant", "dependent"]):
            facts["relationship"] = "partner"
        if _has_any(normalized, ["same as a family visa", "same as family visa", "family visa"]):
            facts["route_comparison"] = "family_visa"
        if _has_any(normalized, ["job offer", "sponsored", "licensed sponsor", "certificate of sponsorship"]):
            facts["has_job_offer_or_sponsor"] = True
        if "salary" in normalized:
            facts["has_salary"] = True
        if _has_any(normalized, ["occupation code", "soc code"]):
            facts["has_occupation_code"] = True
        if _asks_work_general_rule(normalized):
            facts["asks_general_rule"] = True
    elif category == "student-visas":
        if _has_any(normalized, ["cas", "confirmation of acceptance"]):
            facts["has_cas"] = True
        if _asks_student_general_rule(normalized):
            facts["asks_general_rule"] = True
    elif category == "tourist-short-stay-visas":
        _add_if_present(facts, "visit_purpose", _extract_visit_purpose(normalized))
        _add_if_present(facts, "visit_duration", _extract_visit_duration(normalized))

    return facts


def _add_if_present(facts: dict[str, Any], key: str, value: Any | None) -> None:
    if value is not None:
        facts[key] = value


def _extract_application_location(normalized: str) -> str | None:
    if _has_any(normalized, ["outside the uk", "outside uk", "from outside", "overseas", "abroad"]):
        return "outside_uk"
    if _has_any(normalized, ["inside the uk", "from the uk", "within the uk", "in the uk"]):
        return "inside_uk"
    return None


def _extract_family_relationship(normalized: str) -> str | None:
    return _first_marker_value(
        normalized,
        [
            ("spouse", ["spouse", "wife", "husband"]),
            ("partner", ["partner", "civil partner", "unmarried partner"]),
            ("fiance", ["fiance", "fiancee"]),
            ("child", ["child", "son", "daughter"]),
            ("parent", ["parent", "mother", "father"]),
            ("relative", ["relative", "family member"]),
        ],
    )


def _extract_sponsor_status(normalized: str) -> str | None:
    return _first_marker_value(
        normalized,
        [
            ("british_citizen", ["british citizen", "british national"]),
            ("settled", ["settled", "ilr", "indefinite leave"]),
            ("refugee", ["refugee"]),
            ("humanitarian_protection", ["humanitarian protection"]),
            ("pre_settled", ["pre-settled", "pre settled"]),
        ],
    )


def _extract_visit_purpose(normalized: str) -> str | None:
    return _first_marker_value(
        normalized,
        [
            ("holiday", ["holiday", "tourism", "tourist"]),
            ("family_visit", ["family", "visit relatives", "visit my parents"]),
            ("business", ["business", "conference", "meeting"]),
            ("study", ["study", "course"]),
            ("medical", ["medical", "treatment"]),
        ],
    )


def _extract_visit_duration(normalized: str) -> str | None:
    match = re.search(r"\b(\d+|one|two|three|four|five|six)\s+(day|days|week|weeks|month|months)\b", normalized)
    if match:
        return match.group(0)
    if _has_any(normalized, ["six months", "6 months"]):
        return "six months"
    return None


def _asks_family_general_rule(normalized: str) -> bool:
    return _has_any(
        normalized,
        [
            "income requirement",
            "financial requirement",
            "minimum income",
            "fiance",
            "fiancee",
            "parent of a child",
            "parent route",
            "apply as a parent",
        ],
    )


def _asks_work_general_rule(normalized: str) -> bool:
    return _has_any(
        normalized,
        [
            "salary threshold",
            "salary requirement",
            "salary requirements",
            "going rate",
            "minimum salary",
            "certificate of sponsorship",
            "global talent",
            "no sponsor",
            "without a sponsor",
            "seasonal worker",
            "dependant",
            "dependent",
        ],
    )


def _asks_student_general_rule(normalized: str) -> bool:
    return _has_any(
        normalized,
        [
            "dependant",
            "dependent",
            "partner and children",
            "bring my child",
            "graduate route",
            "graduate visa",
            "after my course",
            "after my degree",
            "finished a uk degree",
            "finished uk degree",
            "completed a uk degree",
        ],
    )


def _first_marker_value(normalized: str, marker_groups: list[tuple[str, list[str]]]) -> str | None:
    for value, markers in marker_groups:
        if _has_any(normalized, markers):
            return value
    return None


def _has_any(value: str, markers: list[str]) -> bool:
    return any(marker in value for marker in markers)
