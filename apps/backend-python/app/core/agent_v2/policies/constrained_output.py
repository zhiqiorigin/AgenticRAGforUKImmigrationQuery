from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import re

from app.core.agent_v2.contracts import DraftAnswer


@dataclass(frozen=True)
class ConstrainedOutputContract:
    answer_type: str


class ConstrainedOutputPolicy:
    """Honour explicit minimal-answer contracts after grounded generation."""

    warning_code = "constrained_output_contract_applied"

    def detect(
        self,
        *,
        question: str,
        system_prompt: str | None,
    ) -> ConstrainedOutputContract | None:
        text = " ".join(part for part in [system_prompt or "", question] if part).lower()
        if any(
            marker in text
            for marker in (
                "return exactly one numeric value",
                "reply with one number only",
                "reply with a single number only",
            )
        ):
            return ConstrainedOutputContract(answer_type="number")
        if any(
            marker in text
            for marker in (
                'return exactly "yes" or "no"',
                "reply yes or no only",
                "answer yes or no only",
            )
        ):
            return ConstrainedOutputContract(answer_type="boolean")
        if "return exactly one option label" in text:
            return ConstrainedOutputContract(answer_type="choice")
        if "return only the shortest direct answer needed" in text:
            return ConstrainedOutputContract(answer_type="short_text")
        return None

    def apply(
        self,
        *,
        draft: DraftAnswer,
        question: str,
        system_prompt: str | None,
    ) -> tuple[DraftAnswer, bool]:
        contract = self.detect(question=question, system_prompt=system_prompt)
        if contract is None or draft.answer_type not in {"direct", "rule_answer"}:
            return draft, False

        answer = self._extract(answer=draft.answer, answer_type=contract.answer_type, question=question)
        if answer is None or answer == draft.answer.strip():
            return draft, False

        return (
            DraftAnswer(
                answer_type=draft.answer_type,
                answer=answer,
                claim_to_citation_ids=draft.claim_to_citation_ids,
                warnings=list(dict.fromkeys([*draft.warnings, self.warning_code])),
            ),
            True,
        )

    def _extract(self, *, answer: str, answer_type: str, question: str) -> str | None:
        first_statement = self._first_statement(answer)
        if not first_statement:
            return None
        if answer_type == "number":
            money_values = {
                normalized
                for token in re.findall(
                    r"(?:£|GBP\s*)\s*(\d[\d,]*(?:\.\d+)?)",
                    self._without_citation_markers(first_statement),
                    flags=re.IGNORECASE,
                )
                if (normalized := self._normalize_number(token)) is not None
            }
            if len(money_values) == 1 and any(
                marker in question.lower() for marker in ("fee", "cost", "pounds", "how much")
            ):
                return next(iter(money_values))
            values = {
                normalized
                for token in re.findall(
                    r"(?<![A-Za-z])[-+]?\d[\d,]*(?:\.\d+)?",
                    self._without_citation_markers(first_statement),
                )
                if (normalized := self._normalize_number(token)) is not None
            }
            return next(iter(values)) if len(values) == 1 else None
        if answer_type == "boolean":
            tokens = set(re.findall(r"\b(?:yes|no|true|false)\b", first_statement.lower()))
            normalized = {"Yes" if token in {"yes", "true"} else "No" for token in tokens}
            if len(normalized) == 1:
                return next(iter(normalized))
            if self._is_affirmative_free_answer(question=question, statement=first_statement):
                return "Yes"
            return None
        if answer_type == "choice":
            return self._extract_choice(answer=answer, question=question)
        if answer_type == "short_text":
            return first_statement.strip().rstrip(".!?") or None
        return None

    def _first_statement(self, answer: str) -> str:
        cleaned = re.sub(r"^\s{0,3}#{1,6}\s+[^\n]+\n+", "", str(answer).strip())
        first_line = next((line.strip() for line in cleaned.splitlines() if line.strip()), "")
        if not first_line:
            return ""
        sentence = re.split(r"(?<=[.!?])\s+", first_line, maxsplit=1)[0]
        return sentence.strip()

    def _without_citation_markers(self, value: str) -> str:
        return re.sub(r"\[\s*\d+\s*\]", "", value)

    def _normalize_number(self, value: str) -> str | None:
        try:
            number = Decimal(value.replace(",", "").strip())
        except InvalidOperation:
            return None
        return format(number, "f")

    def _is_affirmative_free_answer(self, *, question: str, statement: str) -> bool:
        question_text = question.lower()
        statement_text = statement.lower()
        return (
            any(marker in question_text for marker in ("is it free", "is there no fee", "free to apply"))
            and bool(re.search(r"\b(?:is|are)\s+free(?:\s+to\s+apply)?\b", statement_text))
            and not bool(re.search(r"\b(?:not|isn't|aren't)\s+free\b", statement_text))
        )

    def _extract_choice(self, *, answer: str, question: str) -> str | None:
        options = self._choice_options(question)
        if not options:
            return self._explicit_choice_label(answer)

        explicit_label = self._explicit_choice_label(answer)
        semantic_text = re.sub(
            r"^\s*\(?[A-D]\)?(?:\s*[.):-])?\s*",
            "",
            str(answer).strip(),
            count=1,
            flags=re.IGNORECASE,
        )
        semantic_text = re.sub(
            r"(?im)^\s{0,3}#{1,6}\s+[^\n]+\n+",
            "",
            semantic_text,
            count=1,
        )
        statement = self._choice_relevant_statement(question=question, paragraph=semantic_text)
        if not statement:
            return explicit_label

        normalized_statement = self._normalize_choice_text(statement)
        exact_matches = {
            label
            for label, option_text in options.items()
            if normalized_statement == self._normalize_choice_text(option_text)
        }
        if len(exact_matches) == 1:
            return next(iter(exact_matches))

        numeric_match = self._choice_numeric_match(statement=statement, options=options)
        if numeric_match is None:
            numeric_match = self._choice_short_numeric_line_match(
                answer=semantic_text,
                options=options,
            )
        if numeric_match is not None:
            return numeric_match

        semantic_match = self._choice_semantic_match(
            question=question,
            statement=statement,
            options=options,
        )
        return semantic_match or explicit_label

    def _choice_options(self, question: str) -> dict[str, str]:
        return {
            match.group(1).upper(): match.group(2).strip()
            for match in re.finditer(
                r"(?im)^\s*([A-D])\s*[.)]\s*(.+?)\s*$",
                str(question),
            )
        }

    def choice_options(self, question: str) -> dict[str, str]:
        return self._choice_options(question)

    def _explicit_choice_label(self, answer: str) -> str | None:
        labels = set(
            re.findall(
                r"^\s*\(?([A-D])\)?(?:\s*[.):-]|\s*$)",
                str(answer),
                flags=re.IGNORECASE | re.MULTILINE,
            )
        )
        return next(iter(labels)).upper() if len(labels) == 1 else None

    def _choice_numeric_match(self, *, statement: str, options: dict[str, str]) -> str | None:
        statement_values = self._numeric_values(statement)
        candidates = {
            label
            for label, option_text in options.items()
            if self._numeric_values(option_text) & statement_values
        }
        return next(iter(candidates)) if len(candidates) == 1 else None

    def _numeric_values(self, value: str) -> set[str]:
        return {
            normalized
            for token in re.findall(
                r"(?<![A-Za-z])[-+]?\d[\d,]*(?:\.\d+)?",
                self._without_citation_markers(value),
            )
            if (normalized := self._normalize_number(token)) is not None
        }

    def numeric_values(self, value: str) -> set[str]:
        return self._numeric_values(value)

    def _choice_short_numeric_line_match(
        self,
        *,
        answer: str,
        options: dict[str, str],
    ) -> str | None:
        """Use an early standalone scalar line before later explanatory values."""

        for line in (item.strip() for item in str(answer).splitlines() if item.strip()):
            cleaned = self._without_citation_markers(line)
            if len(re.findall(r"[A-Za-z0-9]+", cleaned)) > 8:
                continue
            values = self._numeric_values(cleaned)
            if not values:
                continue
            candidates = {
                label
                for label, option_text in options.items()
                if self._numeric_values(option_text) & values
            }
            if len(candidates) == 1:
                return next(iter(candidates))
        return None

    def _choice_semantic_match(
        self,
        *,
        question: str,
        statement: str,
        options: dict[str, str],
    ) -> str | None:
        normalized_options = {
            self._normalize_choice_text(option_text): label
            for label, option_text in options.items()
        }
        statement_text = statement.lower()
        if "it depends" in statement_text or "depends on" in statement_text:
            return normalized_options.get("it depends") or normalized_options.get("depends")
        if "not stated" in statement_text:
            return normalized_options.get("not stated")
        if any(
            marker in statement_text
            for marker in (
                "cannot answer", "can't answer", "could not find enough",
                "not enough evidence", "cannot determine", "unrelated to",
            )
        ):
            return None

        no_label = normalized_options.get("no")
        yes_label = normalized_options.get("yes")
        if not no_label or not yes_label:
            return None

        question_text = question.split("Choose one option.", 1)[0].lower()
        if any(marker in question_text for marker in ("is it free", "is there a fee", "free to apply")):
            if re.search(r"\b(?:is|it['’]s)\s+free\s+to\s+apply\b", statement_text):
                return yes_label
            if re.search(r"\b(?:no fee|free of charge)\b", statement_text):
                return no_label

        if "sufficient" in question_text and "instead of" in statement_text:
            return no_label

        # Conditions can contain incidental negation (for example, "if they
        # are not British") while the main clause directly answers Yes. Keep
        # polarity classification on the main clause unless the question asks
        # about that condition itself.
        polarity_text = re.split(r"\b(?:if|unless|provided that)\b", statement_text, maxsplit=1)[0]

        negative_patterns = (
            r"\bcannot\b", r"\bcan't\b", r"\bcan not\b", r"\bmust not\b",
            r"\bshould not\b", r"\bdoes not\b", r"\bdo not\b", r"\bis not\b",
            r"\bare not\b", r"\bnot allowed\b", r"\bnot eligible\b",
            r"\bnot required\b", r"\bwill not\b", r"\bno fee\b", r"\bthere is no\b",
        )
        if any(re.search(pattern, polarity_text) for pattern in negative_patterns):
            return no_label

        if (
            question_text.lstrip().startswith("can ")
            and " before " in question_text
            and re.search(r"\bmust\b.+\bbefore\b", polarity_text)
        ):
            return no_label

        auxiliary = next(
            (
                item
                for item in ("can", "may", "must", "should", "does", "do", "is", "are", "will")
                if question_text.lstrip().startswith(f"{item} ")
            ),
            None,
        )
        affirmative_patterns = {
            "can": (r"\bcan\b", r"\ballows?\b"),
            "may": (r"\bmay\b", r"\bcan\b"),
            "must": (r"\bmust\b", r"\brequired\b", r"\bneeds?\b"),
            "should": (r"\bshould\b",),
            "does": (r"\bdoes\b", r"\bneeds?\b", r"\bcontinues?\b"),
            "do": (r"\bdo\b", r"\bneed\b"),
            "is": (r"\bis\b", r"\bcan\b"),
            "are": (r"\bare\b", r"\bcan\b"),
            "will": (r"\bwill\b",),
        }
        if auxiliary and any(
            re.search(pattern, statement_text)
            for pattern in affirmative_patterns.get(auxiliary, ())
        ):
            return yes_label

        if len(self._choice_terms(question_text) & self._choice_terms(statement_text)) >= 3:
            return yes_label
        return None

    def _choice_relevant_statement(self, *, question: str, paragraph: str) -> str:
        statements = [
            item.strip()
            for item in re.split(r"(?<=[.!?])\s+", paragraph)
            if item.strip()
        ]
        if not statements:
            return ""
        question_text = question.split("Choose one option.", 1)[0]
        question_terms = self._choice_terms(question_text)
        return max(
            statements,
            key=lambda item: (
                len(question_terms & self._choice_terms(item)),
                -len(self._choice_terms(item) - question_terms),
            ),
        )

    def _normalize_choice_text(self, value: str) -> str:
        return " ".join(re.sub(r"[^a-z0-9]+", " ", str(value).lower()).split())

    def normalize_choice_text(self, value: str) -> str:
        return self._normalize_choice_text(value)

    def _choice_terms(self, value: str) -> set[str]:
        stopwords = {
            "and", "are", "can", "does", "for", "from", "have", "into", "may",
            "must", "not", "one", "option", "should", "that", "the", "their",
            "this", "uk", "visa", "will", "with", "you", "your",
        }
        return {
            token
            for token in re.findall(r"[a-z0-9]+", value.lower())
            if len(token) >= 3 and token not in stopwords
        }
