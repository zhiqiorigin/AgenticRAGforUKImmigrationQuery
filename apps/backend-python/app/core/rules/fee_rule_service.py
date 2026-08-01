from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.schemas.citation import Citation


@dataclass(frozen=True)
class FeeRule:
    id: str
    category: str
    intent: str
    facts: dict[str, Any]
    amount: str
    answer_template: str
    route_label: str
    source_title: str
    source_url: str
    source_section: str
    source_snippet: str


@dataclass(frozen=True)
class FeeRuleMatch:
    rule: FeeRule
    facts: dict[str, Any]

    @property
    def answer(self) -> str:
        return self.rule.answer_template.format(
            amount=self.rule.amount,
            relationship_label=_relationship_label(str(self.facts.get("relationship", ""))),
            route_label=self.rule.route_label,
        )

    @property
    def citation(self) -> Citation:
        return Citation(
            source_id=self.rule.id,
            title=self.rule.source_title,
            url=self.rule.source_url,
            category=self.rule.category,
            section_title=self.rule.source_section,
            snippet=self.rule.source_snippet,
            score=1.0,
        )


class FeeRuleService:
    def __init__(self):
        self.rules = _load_rules()

    def match(
        self,
        *,
        category: str | None,
        intent: str,
        facts: dict[str, Any],
    ) -> FeeRuleMatch | None:
        if not category:
            return None

        for rule in self.rules:
            if rule.category != category:
                continue
            if rule.intent != intent:
                continue
            if not _facts_match(rule.facts, facts):
                continue
            return FeeRuleMatch(rule=rule, facts=facts)

        return None


@lru_cache()
def _load_rules() -> tuple[FeeRule, ...]:
    path = Path(__file__).with_name("fee_rules.json")
    payload = json.loads(path.read_text(encoding="utf-8"))
    return tuple(
        FeeRule(
            id=item["id"],
            category=item["category"],
            intent=item["intent"],
            facts=item.get("facts") or _legacy_facts(item),
            amount=item["amount"],
            answer_template=item["answer_template"],
            route_label=item.get("route_label", item["category"]),
            source_title=item["source_title"],
            source_url=item["source_url"],
            source_section=item["source_section"],
            source_snippet=item["source_snippet"],
        )
        for item in payload
    )


def _facts_match(required_facts: dict[str, Any], actual_facts: dict[str, Any]) -> bool:
    for key, expected in required_facts.items():
        actual = actual_facts.get(key)
        if isinstance(expected, list):
            if actual not in expected:
                return False
        elif actual != expected:
            return False
    return True


def _legacy_facts(item: dict[str, Any]) -> dict[str, Any]:
    facts: dict[str, Any] = {}
    if "relationships" in item:
        facts["relationship"] = item["relationships"]
    if "application_location" in item:
        facts["application_location"] = item["application_location"]
    return facts


def _relationship_label(value: str) -> str:
    labels = {
        "spouse": "spouse",
        "partner": "partner",
        "parent": "parent",
        "child": "child",
    }
    return labels.get(value, value.replace("_", " "))
