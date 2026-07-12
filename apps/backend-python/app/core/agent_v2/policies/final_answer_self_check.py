import re

from app.core.agent_v2.contracts import DraftAnswer
from app.core.agent_v2.prompts import NO_EVIDENCE_ANSWER


class FinalAnswerSelfCheckPolicy:
    """Apply critic findings to the final draft without asking another model."""

    warning_code = "final_answer_self_check_removed_unsupported_claims"
    meta_warning_code = "final_answer_self_check_removed_meta_evidence_wording"

    def apply(self, *, draft: DraftAnswer, decision) -> tuple[DraftAnswer, list[str]]:
        if draft.answer_type != "direct":
            return draft, []
        claims = self._claims_for_final_removal(decision)
        answer, removed_claims = self._remove_claims_from_answer(draft.answer, claims)
        answer, removed_meta = self._remove_meta_evidence_wording(answer)
        removed_items = [*removed_claims, *removed_meta]
        if not removed_items:
            return draft, []
        warnings = [*draft.warnings]
        if removed_claims:
            warnings.append(self.warning_code)
        if removed_meta:
            warnings.append(self.meta_warning_code)
        warnings = list(dict.fromkeys(warnings))
        if not removed_claims:
            if not answer:
                return DraftAnswer(answer_type="no_evidence", answer=NO_EVIDENCE_ANSWER), removed_items
            return (
                DraftAnswer(
                    answer_type=draft.answer_type,
                    answer=answer,
                    claim_to_citation_ids=draft.claim_to_citation_ids,
                    warnings=warnings,
                ),
                removed_items,
            )
        if not answer:
            return DraftAnswer(answer_type="no_evidence", answer=NO_EVIDENCE_ANSWER), removed_items
        return (
            DraftAnswer(
                answer_type=draft.answer_type,
                answer=answer,
                claim_to_citation_ids=draft.claim_to_citation_ids,
                warnings=warnings,
            ),
            removed_items,
        )

    def _claims_for_final_removal(self, decision) -> list[str]:
        return [
            claim
            for claim in dict.fromkeys(
                [
                    *getattr(decision, "unsupported_claims", []),
                    *getattr(decision, "overgeneralized_claims", []),
                ]
            )
            if isinstance(claim, str) and len(claim.split()) >= 2
        ]

    def _remove_claims_from_answer(self, answer: str, claims: list[str]) -> tuple[str, list[str]]:
        if not claims:
            return answer, []
        remaining = answer
        removed: list[str] = []
        for claim in claims:
            updated = self._remove_claim(remaining, claim)
            if updated != remaining:
                remaining = updated
                removed.append(claim)
        return self._clean_answer_text(remaining), removed

    def _remove_claim(self, answer: str, claim: str) -> str:
        normalized_claim = self._normalize_for_match(claim)
        if not normalized_claim:
            return answer
        spans = self._sentence_spans(answer)
        for start, end in spans:
            sentence = answer[start:end]
            if normalized_claim in self._normalize_for_match(sentence):
                return f"{answer[:start]}{answer[end:]}"
        if self._normalize_for_match(answer) == normalized_claim:
            return ""
        if claim in answer:
            return answer.replace(claim, "")
        return answer

    def _remove_meta_evidence_wording(self, answer: str) -> tuple[str, list[str]]:
        """Remove source-check and internal evidence-process wording from user output."""

        remaining = answer
        removed: list[str] = []

        paragraphs = re.split(r"\n\s*\n", remaining)
        kept_paragraphs: list[str] = []
        for paragraph in paragraphs:
            cleaned = paragraph.strip()
            if not cleaned:
                continue
            without_meta_clauses = self._remove_disposable_meta_clauses(cleaned)
            if without_meta_clauses != cleaned:
                removed.append(cleaned)
            if not without_meta_clauses.strip():
                continue
            rewritten = self._rewrite_meta_sentence(without_meta_clauses)
            if rewritten != without_meta_clauses and cleaned not in removed:
                removed.append(cleaned)
            if rewritten.strip():
                kept_paragraphs.append(rewritten.strip())
        remaining = "\n\n".join(kept_paragraphs)
        return self._clean_answer_text(remaining), removed

    def _remove_disposable_meta_clauses(self, paragraph: str) -> str:
        disposable_patterns = [
            r"(?:^|(?<=[.!?])\s+)(?:note:\s*)?(?:please\s+)?check\s+(?:the\s+)?(?:official\s+)?(?:cited\s+)?gov\.?uk\b.*$",
            r"(?:^|(?<=[.!?])\s+)(?:note:\s*)?check\s+the\s+official\s+government\s+website\b.*$",
            r"(?:^|(?<=[.!?])\s+)(?:note\s+that\s+)?this\s+answer\s+is\s+based\s+on\s+(?:the\s+)?(?:accepted evidence|provided evidence|gov\.?uk guidance|guidance|snippets)\b.*$",
            r"(?:^|(?<=[.!?])\s+)(?:note\s+that\s+)?guidance\s+can\s+change\b.*$",
            r"(?:^|(?<=[.!?])\s+)(?:note:\s*)?.*?\bguidance\s+can\s+change\b.*$",
            r"(?:^|(?<=[.!?])\s+).*?\bmost\s+up-to-date\s+(?:information|guidance)\b.*$",
            r"(?:^|(?<=[.!?])\s+).*?\bprovided\s+gov\.?uk\s+snippets\b.*$",
            r"(?:^|(?<=[.!?])\s+).*?\bprovided\s+snippets\b.*$",
            r"(?:^|(?<=[.!?])\s+).*?\bavailable\s+evidence\s+does\s+not\b.*$",
        ]
        cleaned = paragraph
        for pattern in disposable_patterns:
            cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE).strip()
        return cleaned

    def _rewrite_meta_sentence(self, paragraph: str) -> str:
        rewritten = paragraph
        rewritten = re.sub(
            r"\bThe accepted evidence states that\s+",
            "",
            rewritten,
            flags=re.IGNORECASE,
        )
        rewritten = re.sub(
            r"\bAccepted evidence states that\s+",
            "",
            rewritten,
            flags=re.IGNORECASE,
        )
        rewritten = re.sub(
            r"\bThe provided evidence states that\s+",
            "",
            rewritten,
            flags=re.IGNORECASE,
        )
        rewritten = re.sub(
            r"\s*\((?:Snippet|Source|Evidence)\s*\[\d+\]\)\s*",
            " ",
            rewritten,
            flags=re.IGNORECASE,
        )
        rewritten = re.sub(r"\s*\(see\s+\[\d+\](?:\s+and\s+\[\d+\])?\)\s*", " ", rewritten, flags=re.IGNORECASE)
        return re.sub(r"\s+", " ", rewritten).strip()

    def _sentence_spans(self, text: str) -> list[tuple[int, int]]:
        spans: list[tuple[int, int]] = []
        start = 0
        for match in re.finditer(r"[^.!?\n]+(?:[.!?]+|\n+|$)", text):
            segment = match.group(0)
            if segment.strip():
                spans.append((match.start(), match.end()))
            start = match.end()
        if start < len(text) and text[start:].strip():
            spans.append((start, len(text)))
        return spans or [(0, len(text))]

    def _normalize_for_match(self, value: str) -> str:
        return " ".join(value.lower().split()).strip()

    def _clean_answer_text(self, value: str) -> str:
        lines = []
        for line in value.splitlines():
            cleaned = re.sub(r"\s+", " ", line).strip()
            cleaned = re.sub(r"^[\-*]\s*$", "", cleaned).strip()
            if cleaned:
                lines.append(cleaned)
        return "\n".join(lines).strip()
