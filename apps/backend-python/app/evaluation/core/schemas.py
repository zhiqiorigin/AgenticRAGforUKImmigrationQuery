from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


SYSTEM_LLM_BASELINE = "llm_baseline"
SYSTEM_RAG_BASELINE = "rag_baseline"
SYSTEM_HYBRID_RERANK_RAG = "hybrid_rerank_rag"
SYSTEM_AGENTIC_RAG = "agentic_rag"

SYSTEMS = [
    SYSTEM_LLM_BASELINE,
    SYSTEM_RAG_BASELINE,
    SYSTEM_HYBRID_RERANK_RAG,
    SYSTEM_AGENTIC_RAG,
]

RAG_SYSTEMS = [
    SYSTEM_RAG_BASELINE,
    SYSTEM_HYBRID_RERANK_RAG,
    SYSTEM_AGENTIC_RAG,
]

DIRECT_ANSWER = "direct_answer"
CLARIFICATION = "clarification"
REFUSAL = "refusal"
NO_EVIDENCE = "no_evidence"

# These are the behavioural labels emitted by AgentV2's final response state.
# Legacy dataset spellings are normalized at the dataset boundary so frozen
# artifacts and scoring use the current contract.
CANONICAL_TOOL_ACTION_LABELS = {
    "hybrid_retrieval",
    "fee_rule",
    "clarification",
    "refusal",
}
CANONICAL_REFLECTION_VERDICTS = {
    "approve",
    "partial",
    "revise",
    "clarify",
    "refuse",
    "refuse_no_evidence",
}
CANONICAL_NEXT_ACTIONS = {
    "return",
    "return_partial",
    "revise",
    "ask_clarification",
    "refuse",
    "redirect",
}
LEGACY_EXPECTED_TOOL_ALIASES = {
    "vector_retrieval": "hybrid_retrieval",
}


def normalize_expected_tool(value: Any) -> str | None:
    if value is None:
        return None
    label = str(value).strip()
    if not label:
        return None
    return LEGACY_EXPECTED_TOOL_ALIASES.get(label, label)

FROZEN_OUTPUT_FIELDS = [
    "case_id",
    "system",
    "question",
    "answer",
    "answer_type",
    "citations",
    "retrieved_contexts",
    "retrieval_diagnostics",
    "agent_state",
    "latency_ms",
    "input_tokens",
    "output_tokens",
    "total_tokens",
    "llm_call_count",
    "retrieval_call_count",
    "estimated_cost",
    "error",
]

AUTOMATIC_METRIC_FIELDS = [
    "answer_unit_recall",
    "answer_correctness",
    "condition_accuracy",
    "citation_precision",
    "citation_recall",
    "unsupported_claim_rate",
    "context_precision",
    "context_recall",
    "faithfulness",
    "answer_relevancy",
    "response_control_accuracy",
    "unsupported_answer",
    "false_refusal",
    "workflow_decision_correct",
    "tool_selection_correct",
    "reflection_decision_correct",
    "next_action_correct",
    "evidence_status_correct",
    "false_approve",
    "agent_step_count",
    "retrieval_retry_used",
    "revision_used",
    "objective_answer_correct",
    "objective_response_valid",
    "objective_response_format_valid",
    "latency_ms",
    "input_tokens",
    "output_tokens",
    "total_tokens",
    "llm_call_count",
    "retrieval_call_count",
]


@dataclass(frozen=True)
class EvidenceSource:
    url: str
    title: str | None = None
    supporting_snippet: str | None = None

    @classmethod
    def from_raw(cls, raw: dict[str, Any]) -> "EvidenceSource":
        return cls(
            url=str(raw.get("url") or ""),
            title=raw.get("title"),
            supporting_snippet=raw.get("supporting_snippet") or raw.get("snippet"),
        )

    def to_json(self) -> dict[str, Any]:
        return {
            "url": self.url,
            "title": self.title,
            "supporting_snippet": self.supporting_snippet,
        }

    @property
    def is_govuk(self) -> bool:
        return self.url.startswith("https://www.gov.uk/")

    @property
    def has_snippet(self) -> bool:
        return bool((self.supporting_snippet or "").strip())


@dataclass(frozen=True)
class EvaluationCase:
    id: str
    question: str
    base_case_id: str | None = None
    perturbation_type: str | None = None
    category: str | None = None
    intent: str | None = None
    difficulty: str | None = None
    tags: list[str] = field(default_factory=list)
    requires_clarification: bool = False
    required_facts: list[str] = field(default_factory=list)
    acceptable_answer_type: str = DIRECT_ANSWER
    gold_answer_points: list[str] = field(default_factory=list)
    gold_sources: list[EvidenceSource] = field(default_factory=list)
    retrieval_relevant_sources: list[EvidenceSource] = field(default_factory=list)
    expected_tool: str | None = None
    expected_evidence_status: str | None = None
    expected_reflection_verdict: str | None = None
    expected_next_action: str | None = None
    source_accessed_at: str | None = None
    notes: str = ""
    objective_answer_type: str | None = None
    gold_answer: str | None = None
    acceptable_answers: list[str] = field(default_factory=list)
    objective_options: dict[str, str] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_raw(cls, raw: dict[str, Any], *, fallback_id: str) -> "EvaluationCase":
        question = raw.get("question")
        if not question and raw.get("turns"):
            question = raw["turns"][-1].get("question")
        if not question:
            raise ValueError(f"Evaluation case {fallback_id} has no question")

        return cls(
            id=str(raw.get("id") or fallback_id),
            question=str(question),
            base_case_id=raw.get("base_case_id"),
            perturbation_type=raw.get("perturbation_type"),
            category=raw.get("category") or raw.get("expected_category"),
            intent=raw.get("intent") or raw.get("expected_intent"),
            difficulty=raw.get("difficulty"),
            tags=[str(item) for item in raw.get("tags") or []],
            requires_clarification=bool(
                raw.get("requires_clarification", raw.get("expected_needs_clarification", False))
            ),
            required_facts=[str(item) for item in raw.get("required_facts") or []],
            acceptable_answer_type=str(raw.get("acceptable_answer_type") or DIRECT_ANSWER),
            gold_answer_points=[
                str(item) for item in raw.get("gold_answer_points") or raw.get("expected_answer_contains") or []
            ],
            gold_sources=[EvidenceSource.from_raw(item) for item in raw.get("gold_sources") or []],
            retrieval_relevant_sources=[
                EvidenceSource.from_raw(item) for item in raw.get("retrieval_relevant_sources") or []
            ],
            expected_tool=normalize_expected_tool(raw.get("expected_tool") or raw.get("expected_selected_tool")),
            expected_evidence_status=raw.get("expected_evidence_status"),
            expected_reflection_verdict=raw.get("expected_reflection_verdict"),
            expected_next_action=raw.get("expected_next_action"),
            source_accessed_at=raw.get("source_accessed_at"),
            notes=str(raw.get("notes") or ""),
            objective_answer_type=raw.get("objective_answer_type"),
            gold_answer=(
                str(raw.get("gold_answer"))
                if raw.get("gold_answer") is not None
                else str(raw.get("gold_option"))
                if raw.get("gold_option") is not None
                else None
            ),
            acceptable_answers=[str(item) for item in raw.get("acceptable_answers") or []],
            objective_options={
                str(key).upper(): str(value)
                for key, value in dict(raw.get("options") or {}).items()
            },
            raw=dict(raw),
        )

    def to_json(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "question": self.question,
            "base_case_id": self.base_case_id,
            "perturbation_type": self.perturbation_type,
            "category": self.category,
            "intent": self.intent,
            "difficulty": self.difficulty,
            "tags": self.tags,
            "requires_clarification": self.requires_clarification,
            "required_facts": self.required_facts,
            "acceptable_answer_type": self.acceptable_answer_type,
            "gold_answer_points": self.gold_answer_points,
            "gold_sources": [source.to_json() for source in self.gold_sources],
            "retrieval_relevant_sources": [source.to_json() for source in self.retrieval_relevant_sources],
            "expected_tool": self.expected_tool,
            "expected_evidence_status": self.expected_evidence_status,
            "expected_reflection_verdict": self.expected_reflection_verdict,
            "expected_next_action": self.expected_next_action,
            "source_accessed_at": self.source_accessed_at,
            "notes": self.notes,
            "objective_answer_type": self.objective_answer_type,
            "gold_answer": self.gold_answer,
            "acceptable_answers": list(self.acceptable_answers),
            "options": dict(self.objective_options),
        }


@dataclass(frozen=True)
class ValidationIssue:
    severity: str
    case_id: str
    field: str
    message: str

    def to_json(self) -> dict[str, str]:
        return {
            "severity": self.severity,
            "case_id": self.case_id,
            "field": self.field,
            "message": self.message,
        }
