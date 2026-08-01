import re

from app.config import settings
from app.core.agent_v2.contracts import AnswerContract


class EvidenceAnswerContextBuilder:
    """Build compact accepted-evidence text for the answer-generation prompt."""

    max_prompt_evidence_chars = 900
    max_prompt_evidence_sentences = 4

    def build(
        self,
        *,
        question: str,
        citations: list,
        coverage: dict[str, list[str]],
        answer_contract: AnswerContract,
    ) -> str:
        focus_terms = self._focus_terms(
            " ".join(
                [
                    question,
                    *[item.requirement_text for item in answer_contract.requirements],
                ]
            )
        )
        ordered = self._prioritize_citations(citations=citations, coverage=coverage)
        limited = ordered[: settings.public_citation_top_k]
        return "\n\n".join(
            f"[{index}] {citation.title} - {citation.section_title or 'Source'}\n"
            f"URL: {citation.url}\n"
            f"{self._focused_snippet(self._clean_currency_text(str(citation.snippet or '')), focus_terms=focus_terms)}"
            for index, citation in enumerate(limited, start=1)
        )

    def _prioritize_citations(self, *, citations: list, coverage: dict[str, list[str]]) -> list:
        coverage_weight: dict[str, int] = {}
        first_coverage_index: dict[str, int] = {}
        for point_index, source_ids in enumerate(coverage.values()):
            for source_id in source_ids:
                coverage_weight[source_id] = coverage_weight.get(source_id, 0) + 1
                first_coverage_index.setdefault(source_id, point_index)
        original_index = {getattr(citation, "source_id", ""): index for index, citation in enumerate(citations)}
        return sorted(
            citations,
            key=lambda citation: (
                -coverage_weight.get(getattr(citation, "source_id", ""), 0),
                first_coverage_index.get(getattr(citation, "source_id", ""), len(coverage) + 1),
                original_index.get(getattr(citation, "source_id", ""), len(citations)),
            ),
        )

    def _focused_snippet(self, snippet: str, *, focus_terms: set[str]) -> str:
        normalized = " ".join(snippet.split())
        if len(normalized) <= self.max_prompt_evidence_chars:
            return normalized
        sentences = self._sentence_fragments(normalized)
        scored = [
            (index, sentence, len(self._focus_terms(sentence) & focus_terms))
            for index, sentence in enumerate(sentences)
        ]
        selected_indexes = {
            index
            for index, _, score in sorted(scored, key=lambda item: (-item[2], item[0]))
            if score > 0
        }
        if not selected_indexes:
            return self._truncate_text(normalized)
        selected = [
            sentence
            for index, sentence in enumerate(sentences)
            if index in selected_indexes
        ][: self.max_prompt_evidence_sentences]
        focused = " ".join(selected)
        return self._truncate_text(focused or normalized)

    def _sentence_fragments(self, text: str) -> list[str]:
        fragments = [item.strip() for item in re.split(r"(?<=[.!?])\s+", text) if item.strip()]
        return fragments or [text]

    def _focus_terms(self, text: str) -> set[str]:
        stopwords = {
            "about", "above", "after", "also", "answer", "apply", "applying", "before",
            "can", "could", "does", "from", "gov", "govuk", "have", "help", "need",
            "needs", "question", "should", "that", "the", "their", "there", "this",
            "using", "visa", "what", "when", "with", "would", "you", "your",
        }
        short_terms = {"eta", "ilr", "bno", "cas", "euss", "ihs"}
        terms: set[str] = set()
        for token in re.findall(r"[a-z0-9]+", text.lower()):
            if (len(token) < 4 and token not in short_terms) or token in stopwords:
                continue
            terms.add(token)
            if len(token) > 4 and token.endswith("s"):
                terms.add(token[:-1])
        return terms

    def _truncate_text(self, text: str) -> str:
        if len(text) <= self.max_prompt_evidence_chars:
            return text
        trimmed = text[: self.max_prompt_evidence_chars].rstrip()
        sentence_end = max(trimmed.rfind("."), trimmed.rfind("!"), trimmed.rfind("?"))
        if sentence_end >= int(self.max_prompt_evidence_chars * 0.5):
            return trimmed[: sentence_end + 1]
        return f"{trimmed}..."

    def _clean_currency_text(self, text: str) -> str:
        pound = chr(163)
        return (
            text.replace(chr(0x62E2), pound)
            .replace("GBP", pound)
            .replace("gbp", pound)
            .replace("\u9394?", pound)
        )
