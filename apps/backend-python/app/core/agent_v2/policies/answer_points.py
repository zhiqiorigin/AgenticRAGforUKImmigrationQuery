from __future__ import annotations

from app.core.agent_v2.contracts.plans import AnswerPoint, AnswerPointKind


_KIND_MARKERS: tuple[tuple[AnswerPointKind, tuple[str, ...]], ...] = (
    ("fees", ("fee", "fees", "cost", "how much", "minimum income", "income requirement", "financial requirement")),
    ("documents", ("document", "documents", "passport", "share code", "certificate")),
    ("deadline", ("deadline", "how long", "when can", "when do", "when should", "within")),
    ("exception", ("exception", "unless", "exempt", "without")),
    ("next_step", ("next step", "how do i apply", "what should i do", "appeal")),
    ("eligibility", ("eligible", "eligibility", "can i", "who can")),
)


def build_answer_points(*, question: str, intent: str, missing_facts: list[str]) -> list[AnswerPoint]:
    normalized = question.lower()
    kinds = [kind for kind, markers in _KIND_MARKERS if any(marker in normalized for marker in markers)]
    if not kinds:
        kinds = [intent if intent in {item[0] for item in _KIND_MARKERS} else "general"]

    points: list[AnswerPoint] = []
    for kind in dict.fromkeys(kinds):
        points.append(
            AnswerPoint(
                id=f"{kind}_{len(points) + 1}",
                kind=kind,
                text=_point_text(kind=kind, question=question),
                requires_user_fact=bool(missing_facts),
            )
        )
    return points


def _point_text(*, kind: AnswerPointKind, question: str) -> str:
    labels = {
        "eligibility": "Eligibility or requirement requested by the user",
        "fees": "Applicable fee or cost requested by the user",
        "documents": "Documents or evidence requested by the user",
        "deadline": "Deadline or timing requested by the user",
        "exception": "Exception or exclusion requested by the user",
        "next_step": "Next action requested by the user",
        "general": "Direct answer requested by the user",
    }
    return f"{labels[kind]}: {question}"
