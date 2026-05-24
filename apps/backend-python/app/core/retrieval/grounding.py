"""Query-specific grounding hints derived from retrieved evidence."""

from app.core.retrieval.service import RetrievalResult


class RetrievalGroundingAdvisor:
    """Builds narrow prompt hints when retrieval evidence is easy to misread."""

    def build_hint(self, *, question: str, results: list[RetrievalResult]) -> str:
        normalized_question = question.lower()
        normalized_context = "\n".join(result.content for result in results).lower()

        if self._is_family_partner_fee_question(normalized_question, normalized_context):
            return (
                "Grounding hint: The user is asking about joining a spouse/partner from outside the UK. "
                "Use the fee row 'Cost if joining your partner, parent or child' and the 'Apply outside the UK' "
                "column. Do not use the adult-dependent-relative fee row."
            )

        return ""

    def _is_family_partner_fee_question(self, question: str, context: str) -> bool:
        return (
            "family visa" in question
            and any(term in question for term in ["spouse", "partner"])
            and any(term in question for term in ["outside the uk", "outside uk", "from outside"])
            and "cost if joining your partner, parent or child" in context
        )
