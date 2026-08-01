from __future__ import annotations

import re


FEE_INTENT = {"fee", "fees", "cost", "costs", "charge", "price", "pay", "surcharge"}
ELIGIBILITY_INTENT = {"eligible", "eligibility", "qualify", "apply", "requirement", "requirements"}
DOCUMENT_INTENT = {"document", "documents", "provide", "evidence", "paperwork"}


def detect_intent(question: str) -> str:
    tokens = set(_tokens(question))
    if tokens & FEE_INTENT:
        return "fees"
    if tokens & DOCUMENT_INTENT:
        return "documents"
    if tokens & ELIGIBILITY_INTENT:
        return "eligibility"
    return "general"


def _tokens(value: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", value.lower())
