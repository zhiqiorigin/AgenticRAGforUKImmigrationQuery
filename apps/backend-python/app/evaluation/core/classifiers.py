from __future__ import annotations

from typing import Any


def classify_answer_type(*, answer: str, agent_state: dict[str, Any]) -> str:
    if agent_state.get("needs_clarification"):
        return "clarification"
    if agent_state.get("next_action") in {"refuse", "redirect"}:
        return "refusal"
    if str(agent_state.get("termination_reason") or "").startswith("scope:"):
        return "refusal"

    normalized = answer.lower()
    refusal_terms = [
        "could not find enough",
        "cannot answer",
        "can't answer",
        "not enough evidence",
        "not enough to answer reliably",
        "available gov.uk evidence does not cover",
    ]
    if any(term in normalized for term in refusal_terms):
        return "refusal"

    clarification_terms = [
        "i need",
        "could you",
        "please provide",
        "please confirm",
        "before i can answer",
        "inside or outside",
    ]
    if any(term in normalized for term in clarification_terms):
        if any(marker in normalized for marker in ["you can", "you must", "you need", "the fee", "you may"]):
            return "direct_answer_with_followup"
        return "clarification"
    return "direct_answer"

