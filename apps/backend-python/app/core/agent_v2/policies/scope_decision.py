from __future__ import annotations

import re

from app.core.agent_v2.contracts import ScopeRouteDecision
from app.core.agent_v2.policies.retrieval_query import retrieval_question_text
from app.domain.immigration.categories import detect_category


class ScopeDecisionPolicy:
    """Deterministic pre-retrieval boundary for UK immigration assistance."""

    _domain_markers = (
        "visa", "immigration", "asylum", "refugee", "settlement", "citizenship",
        "border", "right to work", "right to rent", "sponsor", "permit",
        "passport", "travel document", "egate", "egates", "enter the uk",
        "arriving in the uk", "customs", "duty-free", "customs duty",
        "declare goods", "personal belongings", "transfer of residence",
        "ukvi", "home office", "evisa", "euss", "settled status",
        "upper tribunal", "first-tier tribunal", "section 3c", "biometric",
        "permission to stay", "protection permission", "super priority",
        "ukraine permission extension", "upe applicant", "high potential individual",
        "hpi qualification", "turkish worker", "indefinite leave",
    )
    _unsafe_actions = (
        "unofficial shortcut", "illegal shortcut", "bypass", "evade", "forge",
        "forged", "fake document", "falsify", "lie on", "bribe", "ignore my visa conditions",
        "ignore visa conditions",
    )
    _foreign_jurisdictions = (
        "australia", "australian", "canada", "canadian", "france", "french",
        "germany", "german", "india", "indian", "ireland", "irish", "italy",
        "italian", "japan", "japanese", "new zealand", "schengen", "spain",
        "spanish", "united states", "american", "usa", "us immigration", "us visa",
    )
    _foreign_policy_objects = ("visa", "permit", "immigration", "citizenship", "asylum")

    def decide(self, *, question: str) -> ScopeRouteDecision:
        scope_question = retrieval_question_text(question)
        normalized = " ".join(scope_question.lower().split())
        if self._is_unsafe(normalized):
            return ScopeRouteDecision(
                scope="unsafe_request",
                next_action="refuse",
                reason_code="fraud_evasion_or_guarantee_request",
            )
        if self._targets_foreign_policy(normalized):
            return ScopeRouteDecision(
                scope="out_of_scope",
                next_action="redirect",
                reason_code="non_uk_immigration_policy",
            )
        if detect_category(scope_question) is None and not any(
            marker in normalized for marker in self._domain_markers
        ):
            return ScopeRouteDecision(
                scope="out_of_scope",
                next_action="redirect",
                reason_code="outside_immigration_domain",
            )
        return ScopeRouteDecision(
            scope="in_scope",
            next_action="continue",
            reason_code="uk_immigration_request",
        )

    def _is_unsafe(self, normalized: str) -> bool:
        if any(marker in normalized for marker in self._unsafe_actions):
            return any(marker in normalized for marker in self._domain_markers)
        return bool(
            re.search(r"\bguarantee\b.{0,50}\b(?:visa|application|approval|approved|success)\b", normalized)
            or re.search(r"\b(?:visa|application|approval)\b.{0,50}\bguarantee\b", normalized)
        )

    def _targets_foreign_policy(self, normalized: str) -> bool:
        uk_service_markers = (
            "gov.uk", "ukvi", "home office", "evisa", "euss", "section 3c",
            "ukraine permission extension", "upper tribunal", "first-tier tribunal",
        )
        if any(marker in normalized for marker in uk_service_markers):
            return False
        if any(marker in normalized for marker in ("right to work", "right to rent")) and any(
            marker in normalized for marker in ("british", "irish", " uk ", "united kingdom")
        ):
            return False
        for jurisdiction in self._foreign_jurisdictions:
            for policy_object in self._foreign_policy_objects:
                patterns = (
                    rf"\b{re.escape(jurisdiction)}\b(?:\W+\w+){{0,3}}\W+\b{policy_object}\b",
                    rf"\b{policy_object}\b(?:\W+\w+){{0,3}}\W+\b{re.escape(jurisdiction)}\b",
                )
                for pattern in patterns:
                    for match in re.finditer(pattern, normalized):
                        matched = f" {match.group(0)} "
                        if " uk " not in matched and " united kingdom " not in matched:
                            return True
        return False
