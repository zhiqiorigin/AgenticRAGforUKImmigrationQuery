from __future__ import annotations

import re

from app.core.agent_v2.contracts import DraftAnswer


class MarkdownOutputPolicy:
    """Normalize malformed inline lists without changing answer facts."""

    warning_code = "markdown_output_layout_normalized"
    _list_separator = re.compile(r"\s+[-*•]\s+(?=\S)")
    _heading_with_list = re.compile(
        r"^(?P<heading>\s{0,3}#{1,6}\s+.+?)(?P<separator>\s+[-*•]\s+)(?P<items>.+)$"
    )
    _intro_with_list = re.compile(
        r"^(?P<intro>.+?:)(?P<separator>\s+[-*•]\s+)(?P<items>.+)$"
    )
    _list_line = re.compile(r"^\s*[-*•]\s+(?P<items>.+)$")

    def apply(self, draft: DraftAnswer) -> tuple[DraftAnswer, bool]:
        if draft.answer_type != "direct":
            return draft, False

        answer = self._normalize(draft.answer)
        if answer == draft.answer:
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

    def _normalize(self, answer: str) -> str:
        normalized_lines: list[str] = []
        in_fence = False

        for line in str(answer).splitlines():
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
                normalized_lines.append(line)
                continue
            if in_fence:
                normalized_lines.append(line)
                continue

            replacement = self._normalize_list_line(line)
            if (
                replacement
                and replacement[0].lstrip().startswith("#")
                and normalized_lines
                and normalized_lines[-1].strip()
            ):
                normalized_lines.append("")
            normalized_lines.extend(replacement)

        return "\n".join(normalized_lines).strip()

    def _normalize_list_line(self, line: str) -> list[str]:
        heading_match = self._heading_with_list.match(line)
        if heading_match:
            items = self._split_items(heading_match.group("items"))
            if items:
                return [
                    heading_match.group("heading").rstrip(),
                    "",
                    *[f"- {item}" for item in items],
                ]

        intro_match = self._intro_with_list.match(line)
        if intro_match:
            items = self._split_items(intro_match.group("items"))
            if items:
                return [
                    intro_match.group("intro").rstrip(),
                    "",
                    *[f"- {item}" for item in items],
                ]

        list_match = self._list_line.match(line)
        if list_match:
            items = self._split_items(list_match.group("items"))
            if len(items) > 1:
                return [f"- {item}" for item in items]

        return [line]

    def _split_items(self, value: str) -> list[str]:
        return [
            item.strip()
            for item in self._list_separator.split(value)
            if item.strip()
        ]
