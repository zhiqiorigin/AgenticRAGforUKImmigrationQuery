from __future__ import annotations

import re


_CHOICE_INSTRUCTION = re.compile(
    r"(?im)^\s*choose\s+(?:exactly\s+)?one\s+option\.?\s*$"
)
_CHOICE_LINE = re.compile(r"(?im)^\s*([A-D])\s*[.)]\s+\S.*$")


def retrieval_question_text(question: str) -> str:
    """Remove a displayed multiple-choice block from retrieval-only text.

    The original question, including options, remains available to answer
    generation. Routing and search should use only the factual question stem so
    distractor values cannot alter lexical, semantic, or route selection.
    """

    text = str(question).strip()
    marker = _CHOICE_INSTRUCTION.search(text)
    if marker is None:
        return text
    suffix = text[marker.end() :]
    option_labels = {match.group(1).upper() for match in _CHOICE_LINE.finditer(suffix)}
    if len(option_labels) < 2:
        return text
    stem = text[: marker.start()].strip()
    return stem or text
