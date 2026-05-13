from __future__ import annotations

from typing import Any


def filter_cases_by_turn_mode(
    cases: list[dict[str, Any]],
    include_multi_turn: bool = False,
) -> list[dict[str, Any]]:
    if include_multi_turn:
        return cases
    return [case for case in cases if not case.get("turns")]
