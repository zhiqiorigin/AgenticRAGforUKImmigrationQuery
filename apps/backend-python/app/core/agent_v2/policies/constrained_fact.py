from __future__ import annotations

from dataclasses import dataclass
import re

from app.core.agent_v2.contracts import DraftAnswer
from app.core.agent_v2.policies.constrained_output import ConstrainedOutputPolicy


@dataclass(frozen=True)
class ConstrainedFactMatch:
    draft: DraftAnswer
    supporting_sentence: str
    source_id: str


class ConstrainedFactPolicy:
    """Extract an explicit scalar answer from one aligned evidence sentence.

    This deliberately covers only narrow number and yes/no contracts.  It fails
    open to the normal evidence-answer agent whenever the evidence is ambiguous.
    """

    warning_code = "evidence_bounded_constrained_fact"
    _contract_stopwords = {
        "answer", "exactly", "nothing", "number", "numeric", "only", "one",
        "reply", "return", "single", "value", "with", "yes", "no",
    }
    _general_stopwords = {
        "after", "are", "can", "could", "does", "for", "from", "have", "how",
        "into", "many", "more", "must", "over", "provide", "provides", "stated",
        "that", "the", "their", "this", "uk", "visa", "what", "when", "where",
        "which", "would", "years", "year", "months", "month", "days", "day",
    }

    def __init__(self, output_policy: ConstrainedOutputPolicy | None = None):
        self.output_policy = output_policy or ConstrainedOutputPolicy()

    def extract(
        self,
        *,
        question: str,
        system_prompt: str | None,
        citations: list,
    ) -> ConstrainedFactMatch | None:
        contract = self.output_policy.detect(question=question, system_prompt=system_prompt)
        if contract is None or contract.answer_type not in {"number", "boolean", "choice"}:
            return None

        candidates = self._candidates(question=question, citations=citations)
        if contract.answer_type == "number":
            selected = self._select_number(question=question, candidates=candidates)
        elif contract.answer_type == "boolean":
            selected = self._select_boolean(question=question, candidates=candidates)
        else:
            numeric = self._select_number(question=question, candidates=candidates)
            selected = self._choice_from_numeric(question=question, selected=numeric)
            if selected is None:
                boolean = self._select_boolean(question=question, candidates=candidates)
                selected = self._choice_from_boolean(question=question, selected=boolean)
        if selected is None:
            return None

        answer, sentence, source_id = selected
        return ConstrainedFactMatch(
            draft=DraftAnswer(
                answer_type="direct",
                answer=answer,
                claim_to_citation_ids={"constrained_fact": [source_id]},
                warnings=[self.warning_code],
            ),
            supporting_sentence=sentence,
            source_id=source_id,
        )

    def _choice_from_numeric(
        self,
        *,
        question: str,
        selected: tuple[str, str, str] | None,
    ) -> tuple[str, str, str] | None:
        if selected is None:
            return None
        value, sentence, source_id = selected
        options = self.output_policy.choice_options(question)
        labels = [
            label
            for label, option_text in options.items()
            if value in self.output_policy.numeric_values(option_text)
        ]
        if len(labels) != 1:
            return None
        return labels[0], sentence, source_id

    def _choice_from_boolean(
        self,
        *,
        question: str,
        selected: tuple[str, str, str] | None,
    ) -> tuple[str, str, str] | None:
        if selected is None:
            return None
        value, sentence, source_id = selected
        options = self.output_policy.choice_options(question)
        labels = [
            label
            for label, option_text in options.items()
            if self.output_policy.normalize_choice_text(option_text) == value.lower()
        ]
        if len(labels) != 1:
            return None
        return labels[0], sentence, source_id

    def _candidates(self, *, question: str, citations: list) -> list[tuple[float, str, str, str]]:
        question_terms = self._terms(question)
        candidates: list[tuple[float, str, str, str]] = []
        for citation in citations:
            source_id = str(getattr(citation, "source_id", "") or "")
            snippet = str(getattr(citation, "snippet", "") or "")
            heading_context = " ".join(
                match.group(1)
                for match in re.finditer(r"(?m)^#{1,6}\s+(.+?)\s*$", snippet)
            )
            metadata = " ".join(
                str(value or "")
                for value in (
                    getattr(citation, "title", ""),
                    getattr(citation, "section_title", ""),
                    getattr(citation, "url", ""),
                    heading_context,
                )
            ).lower()
            metadata_overlap = len(question_terms & self._terms(metadata))
            for sentence in self._sentences(snippet):
                sentence_terms = self._terms(sentence)
                overlap = len(question_terms & sentence_terms)
                score = (overlap * 3.0) + min(metadata_overlap, 4) * 0.75
                candidates.append((score, sentence, source_id, metadata))
        return candidates

    def _select_number(
        self,
        *,
        question: str,
        candidates: list[tuple[float, str, str, str]],
    ) -> tuple[str, str, str] | None:
        ranked: list[tuple[float, str, str, str]] = []
        normalized_question = question.lower()
        for base_score, sentence, source_id, metadata in candidates:
            if base_score < 5.0 and not self._strong_route_alignment(
                question=normalized_question,
                metadata=metadata,
            ):
                continue
            values = self._numeric_values(sentence)
            selected_value = self._select_conditional_value(
                question=normalized_question,
                sentence=sentence.lower(),
                values=values,
            )
            if selected_value is None and len(values) == 1:
                selected_value = values[0]
            if selected_value is None:
                continue
            normalized_sentence = sentence.lower()
            if not self._has_decisive_numeric_qualifier(
                question=normalized_question,
                sentence=normalized_sentence,
            ):
                continue
            score = base_score + self._qualifier_score(
                question=normalized_question,
                sentence=normalized_sentence,
                metadata=metadata,
            )
            if score >= 5.0:
                ranked.append((score, selected_value, sentence, source_id))
        if not ranked:
            return None
        ranked.sort(key=lambda item: item[0], reverse=True)
        if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < 1.5 and ranked[0][1] != ranked[1][1]:
            return None
        _, value, sentence, source_id = ranked[0]
        return value, sentence, source_id

    def _select_boolean(
        self,
        *,
        question: str,
        candidates: list[tuple[float, str, str, str]],
    ) -> tuple[str, str, str] | None:
        normalized_question = question.lower()
        ranked: list[tuple[float, str, str, str]] = []
        for base_score, sentence, source_id, metadata in candidates:
            normalized_sentence = sentence.lower()
            answer = self._boolean_answer(
                question=normalized_question,
                sentence=normalized_sentence,
            )
            if answer is None or not self._has_decisive_boolean_qualifier(
                question=normalized_question,
                sentence=normalized_sentence,
            ):
                continue
            score = base_score + self._qualifier_score(
                question=normalized_question,
                sentence=normalized_sentence,
                metadata=metadata,
            )
            if score >= 5.0:
                ranked.append((score, answer, sentence, source_id))
        if not ranked:
            return None
        ranked.sort(key=lambda item: item[0], reverse=True)
        if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < 1.5 and ranked[0][1] != ranked[1][1]:
            return None
        _, answer, sentence, source_id = ranked[0]
        return answer, sentence, source_id

    def _qualifier_score(self, *, question: str, sentence: str, metadata: str) -> float:
        score = 0.0
        required_groups = (
            (("phd", "doctoral"), ("phd", "doctoral")),
            (("permanent", "permanently", "settlement"), ("permanent", "permanently", "settlement")),
            (("outside", "overseas"), ("outside", "overseas")),
        )
        combined = f"{sentence} {metadata}"
        for question_markers, evidence_markers in required_groups:
            if any(marker in question for marker in question_markers):
                if any(marker in combined for marker in evidence_markers):
                    score += 4.0
                else:
                    score -= 8.0

        if any(marker in question for marker in ("parent-route", "parent route")):
            if "uk-family-visa/parent" in metadata or "apply as a parent" in metadata:
                score += 4.0
            else:
                score -= 20.0

        requested_units = {
            unit
            for unit in ("day", "week", "month", "year")
            if re.search(rf"\b{unit}s?\b", question)
        }
        if requested_units:
            if any(re.search(rf"\b{unit}s?\b", sentence) for unit in requested_units):
                score += 5.0
            elif re.search(r"\b(?:days?|weeks?|months?|years?)\b", sentence):
                score -= 6.0

        asks_further_extension = self._asks_further_extension(question)
        if any(marker in question for marker in ("initial", "first")) and not asks_further_extension:
            if any(marker in sentence for marker in ("further", "second", "renewal")):
                score -= 10.0
            else:
                score += 2.0
        if asks_further_extension:
            if "further" in sentence:
                score += 8.0
            else:
                score -= 10.0
        if "retained" not in question and "retained" in sentence and " or " not in sentence:
            score -= 15.0
        return score

    def _boolean_answer(self, *, question: str, sentence: str) -> str | None:
        negative_markers = (
            "cannot", "can't", "can not", "must not", "not allowed", "not eligible",
            "instead of", "only be made in", "only be submitted in", "no fee",
        )
        if any(marker in sentence for marker in negative_markers):
            return "No"
        if "nhs" in question and "free" in question and "nhs" in sentence and "free" in sentence:
            return "Yes"
        if "free" in question and "free" in sentence:
            return "Yes"
        return None

    def _has_decisive_numeric_qualifier(self, *, question: str, sentence: str) -> bool:
        if any(
            marker in question
            for marker in (
                "phd", "doctoral", "permanent", "permanently", "settlement",
                "outside", "overseas", "parent-route", "parent route",
                "minimum age", "maximum age", "youngest", "oldest",
            )
        ):
            return True
        if "initial" in question and not self._asks_further_extension(question):
            return True
        if self._asks_further_extension(question):
            return True
        return (
            any(marker in question for marker in ("standard", "normally", "usual"))
            and " or " in sentence
            and "retained" in sentence
        )

    def _has_decisive_boolean_qualifier(self, *, question: str, sentence: str) -> bool:
        if "nhs" in question and "free" in question:
            return "nhs" in sentence and "free" in sentence
        if any(marker in question for marker in ("outside", "overseas")):
            return any(marker in sentence for marker in ("outside", "overseas"))
        if "waiting" in question:
            return "waiting" in sentence and bool(self._terms(question) & self._terms(sentence))
        if any(marker in question for marker in ("fee", "free")):
            return any(marker in sentence for marker in ("fee", "free"))
        return "sufficient" in question and "instead of" in sentence

    def _asks_further_extension(self, question: str) -> bool:
        return "further" in question and any(
            marker in question for marker in ("extension", "permission", "months", "period")
        )

    def _strong_route_alignment(self, *, question: str, metadata: str) -> bool:
        return (
            any(marker in question for marker in ("parent-route", "parent route"))
            and ("uk-family-visa/parent" in metadata or "apply as a parent" in metadata)
        )

    def _numeric_values(self, sentence: str) -> list[str]:
        without_dates = re.sub(r"\b(?:19|20)\d{2}\b", "", sentence)
        values = []
        for value in re.findall(r"(?<![A-Za-z])\d[\d,]*(?:\.\d+)?", without_dates):
            normalized = value.replace(",", "")
            if normalized not in values:
                values.append(normalized)
        return values

    def _select_conditional_value(
        self,
        *,
        question: str,
        sentence: str,
        values: list[str],
    ) -> str | None:
        if len(values) == 2 and "between" in sentence and " and " in sentence:
            if any(marker in question for marker in ("minimum", "youngest")):
                return values[0]
            if any(marker in question for marker in ("maximum", "oldest")):
                return values[1]
        if len(values) != 2 or " or " not in sentence or "retained" not in sentence:
            return None
        if "retained" in question:
            return values[1]
        if any(marker in question for marker in ("standard", "normally", "usual")):
            return values[0]
        return None

    def _sentences(self, text: str) -> list[str]:
        normalized = re.sub(r"^#{1,6}\s+.*$", "", text, flags=re.MULTILINE)
        return [
            item.strip(" -\t\r\n")
            for item in re.split(r"(?<=[.!?])\s+|\n+", normalized)
            if item.strip(" -\t\r\n")
        ]

    def _terms(self, text: str) -> set[str]:
        terms = set()
        for token in re.findall(r"[a-z0-9]+", text.lower()):
            if len(token) < 3 or token in self._contract_stopwords or token in self._general_stopwords:
                continue
            terms.add(token)
            if len(token) > 4 and token.endswith("s"):
                terms.add(token[:-1])
        return terms
