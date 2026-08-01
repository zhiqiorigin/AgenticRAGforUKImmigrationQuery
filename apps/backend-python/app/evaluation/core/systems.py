from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from app.config import settings
from app.core.agent_v2.service import get_agent_v2_service
from app.core.llm.service import get_llm_service
from app.core.rag.service import get_rag_service
from app.core.rag.prompts import RAG_BASIC_SYSTEM_PROMPT, RAG_SYSTEM_PROMPT
from app.core.rag.vector_service import get_vector_rag_service
from app.database import SessionLocal
from app.evaluation.core.schemas import normalize_expected_tool
from app.evaluation.core.scoring import (
    extract_objective_answer,
    objective_response_format_valid,
)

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


EVALUATION_DIR = Path(__file__).resolve().parent.parent
DEFAULT_RUN_ID = "current"
TIMESTAMP_RUN_ID = "timestamp"


def runtime_provenance() -> dict[str, Any]:
    return {
        "generator": {"provider": settings.llm_provider, "model": settings.llm_model},
        "embedding": {"provider": settings.embedding_provider, "model": settings.embedding_model},
    }

LLM_BASELINE_SYSTEM_PROMPT = """You answer UK immigration questions from general model knowledge only.
You do not have access to GOV.UK retrieval, structured rules, citations, or agent tools.
If important user facts are missing, ask a clarification question instead of guessing.
If you are unsure, say so clearly. Keep the answer concise."""

OBJECTIVE_LLM_BASELINE_SYSTEM_PROMPT = """You are taking a closed-book multiple-choice benchmark about UK immigration.
You must choose the single best answer from the options using your existing knowledge, even when uncertain.
Do not ask questions, refuse, or explain.
Return exactly one uppercase option label: A, B, C, or D."""


@dataclass(frozen=True)
class GoldSource:
    url: str
    title: str | None = None
    supporting_snippet: str | None = None

    @classmethod
    def from_raw(cls, raw: dict[str, Any]) -> "GoldSource":
        return cls(
            url=str(raw.get("url", "")),
            title=raw.get("title"),
            supporting_snippet=raw.get("supporting_snippet") or raw.get("snippet"),
        )


@dataclass(frozen=True)
class EvaluationTurn:
    question: str
    expected_intent: str | None = None
    expected_tool: str | None = None
    expected_reflection_verdict: str | None = None
    expected_next_action: str | None = None
    expected_extracted_facts: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_raw(cls, raw: dict[str, Any]) -> "EvaluationTurn":
        return cls(
            question=str(raw["question"]),
            expected_intent=raw.get("intent") or raw.get("expected_intent"),
            expected_tool=normalize_expected_tool(raw.get("expected_tool") or raw.get("expected_selected_tool")),
            expected_reflection_verdict=raw.get("expected_reflection_verdict"),
            expected_next_action=raw.get("expected_next_action"),
            expected_extracted_facts=dict(raw.get("expected_extracted_facts") or {}),
        )

    def to_json(self) -> dict[str, Any]:
        return {
            "question": self.question,
            "expected_intent": self.expected_intent,
            "expected_tool": self.expected_tool,
            "expected_reflection_verdict": self.expected_reflection_verdict,
            "expected_next_action": self.expected_next_action,
            "expected_extracted_facts": self.expected_extracted_facts,
        }


@dataclass(frozen=True)
class EvaluationCase:
    id: str
    question: str
    base_case_id: str | None = None
    perturbation_type: str | None = None
    category: str | None = None
    topic_slug: str | None = None
    topic_name: str | None = None
    intent: str | None = None
    difficulty: str | None = None
    tags: list[str] = field(default_factory=list)
    requires_clarification: bool = False
    required_facts: list[str] = field(default_factory=list)
    gold_answer_points: list[str] = field(default_factory=list)
    gold_sources: list[GoldSource] = field(default_factory=list)
    retrieval_relevant_sources: list[GoldSource] = field(default_factory=list)
    acceptable_answer_type: str = "direct_answer"
    expected_tool: str | None = None
    expected_evidence_status: str | None = None
    expected_reflection_verdict: str | None = None
    expected_next_action: str | None = None
    expected_section_path: list[str] = field(default_factory=list)
    expected_carried_facts: dict[str, Any] = field(default_factory=dict)
    turns: list[EvaluationTurn] = field(default_factory=list)
    notes: str = ""
    objective_answer_type: str | None = None
    gold_answer: str | None = None
    acceptable_answers: list[str] = field(default_factory=list)
    objective_options: dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_raw(cls, raw: dict[str, Any], *, fallback_id: str) -> "EvaluationCase":
        question = raw.get("question")
        if not question and raw.get("turns"):
            question = raw["turns"][-1]["question"]
        if not question:
            raise ValueError(f"Evaluation case {fallback_id} has no question")

        turns = [EvaluationTurn.from_raw(item) for item in raw.get("turns", [])]
        final_turn = raw["turns"][-1] if raw.get("turns") else {}

        return cls(
            id=str(raw.get("id") or fallback_id),
            question=str(question),
            base_case_id=raw.get("base_case_id"),
            perturbation_type=raw.get("perturbation_type"),
            category=raw.get("category") or raw.get("expected_category"),
            topic_slug=raw.get("topic_slug"),
            topic_name=raw.get("topic_name"),
            intent=raw.get("intent") or raw.get("expected_intent") or final_turn.get("expected_intent"),
            difficulty=raw.get("difficulty"),
            tags=list(raw.get("tags") or []),
            requires_clarification=bool(
                raw.get("requires_clarification", raw.get("expected_needs_clarification", False))
            ),
            required_facts=list(raw.get("required_facts") or raw.get("expected_missing_fact_contains") or []),
            gold_answer_points=list(raw.get("gold_answer_points") or raw.get("expected_answer_contains") or []),
            gold_sources=[GoldSource.from_raw(item) for item in raw.get("gold_sources", [])],
            retrieval_relevant_sources=[
                GoldSource.from_raw(item) for item in raw.get("retrieval_relevant_sources", [])
            ],
            acceptable_answer_type=str(raw.get("acceptable_answer_type") or "direct_answer"),
            expected_tool=normalize_expected_tool(
                raw.get("expected_tool") or raw.get("expected_selected_tool") or final_turn.get("expected_selected_tool")
            ),
            expected_evidence_status=raw.get("expected_evidence_status")
            or final_turn.get("expected_evidence_status"),
            expected_reflection_verdict=raw.get("expected_reflection_verdict")
            or final_turn.get("expected_reflection_verdict"),
            expected_next_action=raw.get("expected_next_action") or final_turn.get("expected_next_action"),
            expected_section_path=list(raw.get("expected_section_path") or []),
            expected_carried_facts=dict(raw.get("expected_carried_facts") or {}),
            turns=turns,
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
        )

    def to_json(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "question": self.question,
            "base_case_id": self.base_case_id,
            "perturbation_type": self.perturbation_type,
            "category": self.category,
            "topic_slug": self.topic_slug,
            "topic_name": self.topic_name,
            "intent": self.intent,
            "difficulty": self.difficulty,
            "tags": self.tags,
            "requires_clarification": self.requires_clarification,
            "required_facts": self.required_facts,
            "gold_answer_points": self.gold_answer_points,
            "gold_sources": [source.__dict__ for source in self.gold_sources],
            "retrieval_relevant_sources": [
                source.__dict__ for source in self.retrieval_relevant_sources
            ],
            "acceptable_answer_type": self.acceptable_answer_type,
            "expected_tool": self.expected_tool,
            "expected_evidence_status": self.expected_evidence_status,
            "expected_reflection_verdict": self.expected_reflection_verdict,
            "expected_next_action": self.expected_next_action,
            "expected_section_path": self.expected_section_path,
            "expected_carried_facts": self.expected_carried_facts,
            "turns": [turn.to_json() for turn in self.turns],
            "notes": self.notes,
            "objective_answer_type": self.objective_answer_type,
            "gold_answer": self.gold_answer,
            "acceptable_answers": list(self.acceptable_answers),
            "options": dict(self.objective_options),
        }


def load_cases(path: Path, *, limit: int | None = None) -> list[EvaluationCase]:
    cases: list[EvaluationCase] = []
    with path.open("r", encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            raw = json.loads(stripped)
            cases.append(EvaluationCase.from_raw(raw, fallback_id=f"case_{line_number}"))
            if limit and len(cases) >= limit:
                break
    return cases


async def generate_system_outputs(
    *,
    cases: list[EvaluationCase],
    systems: list[str],
    top_k: int,
    knowledge_base_id: str | None,
    rag_category_mode: str,
    agent_category_mode: str,
) -> list[dict[str, Any]]:
    llm_service = get_llm_service() if SYSTEM_LLM_BASELINE in systems else None
    rag_service = get_vector_rag_service() if SYSTEM_RAG_BASELINE in systems else None
    hybrid_rag_service = get_rag_service() if SYSTEM_HYBRID_RERANK_RAG in systems else None
    agent_service = get_agent_v2_service() if SYSTEM_AGENTIC_RAG in systems else None
    records: list[dict[str, Any]] = []

    db = SessionLocal()
    try:
        for case in cases:
            for system in systems:
                if system == SYSTEM_LLM_BASELINE:
                    record = await run_llm_baseline(case=case, llm_service=llm_service)
                elif system == SYSTEM_RAG_BASELINE:
                    record = await run_rag_baseline(
                        db=db,
                        case=case,
                        rag_service=rag_service,
                        top_k=top_k,
                        knowledge_base_id=knowledge_base_id,
                        rag_category_mode=rag_category_mode,
                        system=SYSTEM_RAG_BASELINE,
                    )
                elif system == SYSTEM_HYBRID_RERANK_RAG:
                    record = await run_rag_baseline(
                        db=db,
                        case=case,
                        rag_service=hybrid_rag_service,
                        top_k=top_k,
                        knowledge_base_id=knowledge_base_id,
                        rag_category_mode=rag_category_mode,
                        system=SYSTEM_HYBRID_RERANK_RAG,
                    )
                elif system == SYSTEM_AGENTIC_RAG:
                    record = await run_agentic_rag(
                        db=db,
                        case=case,
                        agent_service=agent_service,
                        top_k=top_k,
                        knowledge_base_id=knowledge_base_id,
                        category_mode=agent_category_mode,
                    )
                else:
                    raise ValueError(f"Unsupported evaluation system: {system}")

                records.append(record)
                status = "ERROR" if record.get("error") else "OK"
                print(f"{status:5s} {system:13s} {case.id} ({record['latency_ms']} ms)")
    finally:
        db.close()

    return records


def resolve_run_id(run_id: str) -> str:
    normalized = run_id.strip()
    if not normalized:
        raise ValueError("run_id cannot be empty")
    if normalized == TIMESTAMP_RUN_ID:
        return datetime.now().strftime("%Y%m%d_%H%M%S")
    if Path(normalized).name != normalized:
        raise ValueError("run_id must be a single directory name")
    return normalized

async def run_llm_baseline(*, case: EvaluationCase, llm_service: Any) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        answer = await llm_service.generate(
            prompt=build_llm_prompt(case),
            system_prompt=llm_baseline_generation_system_prompt(case),
        )
        latency_ms = elapsed_ms(started)
        return base_record(
            case=case,
            system=SYSTEM_LLM_BASELINE,
            answer=answer,
            latency_ms=latency_ms,
            citations=[],
            retrieval_count=0,
            agent_state={"mode": SYSTEM_LLM_BASELINE},
            error=None,
        )
    except Exception as exc:  # noqa: BLE001 - evaluation should continue.
        return error_record(case=case, system=SYSTEM_LLM_BASELINE, started=started, error=exc)


async def run_rag_baseline(
    *,
    db: Any,
    case: EvaluationCase,
    rag_service: Any,
    top_k: int,
    knowledge_base_id: str | None,
    rag_category_mode: str,
    system: str = SYSTEM_RAG_BASELINE,
) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        category = case.category if rag_category_mode == "expected" else None
        output_instruction = objective_output_instruction(case)
        # Objective comparisons must isolate retrieval quality. Using the
        # production Hybrid prompt here would change both retrieval and answer
        # generation relative to the vector baseline.
        base_system_prompt = rag_generation_system_prompt(case=case, system=system)
        response = await rag_service.query(
            db=db,
            question=case.question,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=category,
            system_prompt=with_objective_output_contract(
                base_system_prompt,
                case,
            ),
            output_instruction=output_instruction,
        )
        response_dict = response.model_dump(mode="json")
        return base_record(
            case=case,
            system=system,
            answer=response_dict["answer"],
            latency_ms=elapsed_ms(started),
            citations=response_dict.get("citations", []),
            retrieval_count=response_dict.get("retrieval_count", 0),
            agent_state=response_dict.get("agent_state", {}),
            error=None,
        )
    except Exception as exc:  # noqa: BLE001
        return error_record(case=case, system=system, started=started, error=exc)


async def run_agentic_rag(
    *,
    db: Any,
    case: EvaluationCase,
    agent_service: Any,
    top_k: int,
    knowledge_base_id: str | None,
    category_mode: str,
) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        conversation_id: str | None = None
        turn_outputs: list[dict[str, Any]] = []
        turns = case.turns or [EvaluationTurn(question=case.question)]
        response = None
        for turn_index, turn in enumerate(turns, start=1):
            response = await agent_service.query(
                db=db,
                question=turn.question,
                top_k=top_k,
                knowledge_base_id=knowledge_base_id,
                conversation_id=conversation_id,
                category=case.category if category_mode == "expected" else None,
                system_prompt=objective_output_instruction(case),
            )
            conversation_id = response.conversation_id
            response_dict = response.model_dump(mode="json")
            turn_outputs.append(
                sanitize_for_export(
                    {
                        "turn_index": turn_index,
                        "question": turn.question,
                        "answer": response_dict["answer"],
                        "citations": response_dict.get("citations", []),
                        "retrieval_count": response_dict.get("retrieval_count", 0),
                        "agent_state": response_dict.get("agent_state", {}),
                        "conversation_id": response_dict.get("conversation_id"),
                    }
                )
            )
        if response is None:
            raise ValueError(f"Evaluation case {case.id} has no runnable turns")
        response_dict = response.model_dump(mode="json")
        record = base_record(
            case=case,
            system=SYSTEM_AGENTIC_RAG,
            answer=response_dict["answer"],
            latency_ms=elapsed_ms(started),
            citations=response_dict.get("citations", []),
            retrieval_count=response_dict.get("retrieval_count", 0),
            agent_state=response_dict.get("agent_state", {}),
            error=None,
        )
        record["turn_outputs"] = turn_outputs
        record["turn_count"] = len(turn_outputs)
        return record
    except Exception as exc:  # noqa: BLE001
        return error_record(case=case, system=SYSTEM_AGENTIC_RAG, started=started, error=exc)


def build_llm_prompt(case: EvaluationCase) -> str:
    if case.objective_answer_type == "choice":
        return case.question
    if case.turns:
        turns = "\n".join(f"User turn {index}: {turn.question}" for index, turn in enumerate(case.turns, start=1))
        return (
            "Answer the user's UK immigration question using the conversation below.\n"
            "Do not invent fees, dates, or legal requirements. Ask for missing facts when needed.\n\n"
            f"{turns}\n\n"
            f"Answer the latest user turn."
        )
    return (
        "Answer the user's UK immigration question.\n"
        "Do not invent fees, dates, or legal requirements. Ask for missing facts when needed.\n\n"
        f"Question: {case.question}"
    )


def llm_baseline_system_prompt(case: EvaluationCase) -> str:
    """Keep production-style uncertainty behavior out of closed-book MC evaluation."""
    if case.objective_answer_type == "choice":
        return OBJECTIVE_LLM_BASELINE_SYSTEM_PROMPT
    return LLM_BASELINE_SYSTEM_PROMPT


def llm_baseline_generation_system_prompt(case: EvaluationCase) -> str:
    """Build the final LLM-only prompt without repeating choice labels."""
    base_prompt = llm_baseline_system_prompt(case)
    if case.objective_answer_type == "choice":
        return base_prompt
    return with_objective_output_contract(base_prompt, case)


def objective_output_instruction(case: EvaluationCase) -> str | None:
    """Return an evaluation-only output contract without exposing the gold answer."""
    answer_type = case.objective_answer_type
    if not answer_type:
        return None

    rules = {
        "number": (
            "Return exactly one numeric value and nothing else. Do not include units, currency symbols, "
            "dates, explanation, punctuation, Markdown, or citations."
        ),
        "boolean": (
            'Return exactly "Yes" or "No" and nothing else. Do not include explanation, punctuation, '
            "Markdown, or citations."
        ),
        "choice": (
            "Return exactly one option label and nothing else. Do not include the option text, explanation, "
            "punctuation, Markdown, or citations."
        ),
        "short_text": (
            "Return only the shortest direct answer needed. Do not include a sentence, explanation, "
            "Markdown, or citations."
        ),
    }
    rule = rules.get(answer_type)
    if not rule:
        return None

    option_labels = ", ".join(case.objective_options) if answer_type == "choice" else ""
    if option_labels:
        rule = f"{rule} Valid option labels: {option_labels}."
    return f"Objective-answer evaluation output contract: {rule}"


def rag_generation_system_prompt(*, case: EvaluationCase, system: str) -> str:
    """Keep objective RAG comparisons generation-controlled and retrieval-only."""
    if case.objective_answer_type or system == SYSTEM_RAG_BASELINE:
        return RAG_BASIC_SYSTEM_PROMPT
    return RAG_SYSTEM_PROMPT


def objective_output_contract(case: EvaluationCase) -> dict[str, Any] | None:
    """Describe the machine-readable response contract stored with every output."""
    if not case.objective_answer_type:
        return None
    valid_outputs = (
        list(case.objective_options)
        if case.objective_answer_type == "choice"
        else ["Yes", "No"]
        if case.objective_answer_type == "boolean"
        else []
    )
    return {
        "version": "objective_single_value_v1",
        "answer_type": case.objective_answer_type,
        "valid_outputs": valid_outputs,
        "strict": True,
    }


def with_objective_output_contract(base_prompt: str, case: EvaluationCase) -> str:
    instruction = objective_output_instruction(case)
    if not instruction:
        return base_prompt
    return f"{base_prompt}\n\n{instruction}"


def base_record(
    *,
    case: EvaluationCase,
    system: str,
    answer: str,
    latency_ms: int,
    citations: list[dict[str, Any]],
    retrieval_count: int,
    agent_state: dict[str, Any],
    error: str | None,
) -> dict[str, Any]:
    token_usage = dict(agent_state.get("token_usage") or {})
    retrieval_trace = list(agent_state.get("retrieval_trace") or [])
    runtime_usage = runtime_token_usage(
        system=system,
        question=case.question,
        answer=answer,
        citations=citations,
        agent_state=agent_state,
    )
    retrieved_contexts = evaluation_retrieved_contexts(
        system=system,
        citations=citations,
        agent_state=agent_state,
    )
    visible_output_tokens = approximate_tokens(answer)
    objective_prediction = (
        extract_objective_answer(
            answer=answer,
            answer_type=case.objective_answer_type,
            options=case.objective_options,
        )
        if case.objective_answer_type
        else None
    )
    strict_objective_format = (
        objective_response_format_valid(
            answer=answer,
            answer_type=case.objective_answer_type,
            options=case.objective_options,
        )
        if case.objective_answer_type
        else None
    )
    normalized_answer = objective_prediction if case.objective_answer_type else answer
    normalization_status = (
        "strict"
        if strict_objective_format
        else "normalized"
        if objective_prediction is not None
        else "unparseable"
        if case.objective_answer_type
        else None
    )
    return sanitize_for_export(
        {
            "case_id": case.id,
            "base_case_id": case.base_case_id,
            "perturbation_type": case.perturbation_type,
            "system": system,
            "question": case.question,
            "category": case.category,
            "topic_slug": case.topic_slug,
            "topic_name": case.topic_name,
            "intent": case.intent,
            "difficulty": case.difficulty,
            "tags": case.tags,
            "requires_clarification": case.requires_clarification,
            "acceptable_answer_type": case.acceptable_answer_type,
            "objective_output_contract": objective_output_contract(case),
            "objective_predicted_answer": objective_prediction,
            "objective_response_format_valid": strict_objective_format,
            "objective_normalization_status": normalization_status,
            "raw_answer": answer if case.objective_answer_type else None,
            "raw_answer_length": len(answer) if case.objective_answer_type else None,
            "answer": normalized_answer or "",
            "answer_length": len(normalized_answer or ""),
            "citations": citations,
            "citation_count": len(citations),
            "retrieval_count": retrieval_count,
            "retrieval_trace": retrieval_trace,
            "retrieved_contexts": retrieved_contexts,
            "retrieval_diagnostics": retrieval_diagnostics(
                case=case,
                retrieval_trace=retrieval_trace,
                retrieved_contexts=retrieved_contexts,
            ),
            "agent_state": agent_state,
            "latency_ms": latency_ms,
            "input_tokens": runtime_usage.get("input_tokens"),
            "output_tokens": visible_output_tokens,
            "agent_input_tokens": runtime_usage.get("input_tokens"),
            "agent_output_tokens": runtime_usage.get("output_tokens"),
            "agent_total_tokens": runtime_usage.get("total_tokens"),
            "total_tokens": runtime_usage.get("total_tokens"),
            "token_usage_source": runtime_usage.get("source"),
            "estimated_cost": None,
            "generator_provider": settings.llm_provider,
            "generator_model": settings.llm_model,
            "embedding_provider": settings.embedding_provider,
            "embedding_model": settings.embedding_model,
            "error": error,
        }
    )


def runtime_token_usage(
    *,
    system: str,
    question: str,
    answer: str,
    citations: list[dict[str, Any]],
    agent_state: dict[str, Any],
) -> dict[str, Any]:
    usage = dict(agent_state.get("token_usage") or {})
    provider_usage = _normalized_token_usage(usage)
    if provider_usage["total_tokens"] > 0:
        return {**provider_usage, "source": "provider"}
    if system == SYSTEM_AGENTIC_RAG:
        return {**estimate_agentic_token_usage(question=question, answer=answer, agent_state=agent_state), "source": "estimated"}
    if system in {SYSTEM_RAG_BASELINE, SYSTEM_HYBRID_RERANK_RAG}:
        return {**estimate_rag_token_usage(question=question, answer=answer, citations=citations), "source": "estimated"}
    if system == SYSTEM_LLM_BASELINE:
        output_tokens = approximate_tokens(answer)
        input_tokens = approximate_tokens(question)
        return {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "source": "estimated",
        }
    return {"input_tokens": None, "output_tokens": None, "total_tokens": None, "source": "unavailable"}


def _normalized_token_usage(usage: dict[str, Any]) -> dict[str, int]:
    input_tokens = _token_int(usage.get("input_tokens", usage.get("prompt_tokens")))
    output_tokens = _token_int(usage.get("output_tokens", usage.get("completion_tokens")))
    total_tokens = _token_int(usage.get("total_tokens"))
    if total_tokens <= 0 and (input_tokens > 0 or output_tokens > 0):
        total_tokens = input_tokens + output_tokens
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
    }


def _token_int(value: Any) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def estimate_rag_token_usage(
    *,
    question: str,
    answer: str,
    citations: list[dict[str, Any]],
) -> dict[str, int]:
    context_text = " ".join(str(citation.get("snippet") or "") for citation in citations)
    input_tokens = approximate_tokens(" ".join([question, context_text]))
    output_tokens = approximate_tokens(answer)
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
    }


def estimate_agentic_token_usage(
    *,
    question: str,
    answer: str,
    agent_state: dict[str, Any],
) -> dict[str, int]:
    trace_context = _agentic_trace_text(agent_state)
    planning_context = _compact_json(
        {
            "query_plan": agent_state.get("query_plan") or {},
            "retrieval_plan": agent_state.get("retrieval_plan") or {},
            "tool_calls": agent_state.get("tool_calls") or [],
            "retrieval_passes": agent_state.get("retrieval_passes") or [],
            "evidence_pack_summary": agent_state.get("evidence_pack_summary") or {},
            "agent_io_trace": agent_state.get("agent_io_trace") or [],
        }
    )
    model_call_count = estimate_agentic_model_call_count(agent_state=agent_state, answer=answer)
    if model_call_count == 0:
        return {
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
        }
    base_input = approximate_tokens(" ".join([question, planning_context, trace_context]))
    input_tokens = base_input + (model_call_count * 80)
    output_tokens = approximate_tokens(answer) + approximate_tokens(planning_context) // 8
    total_tokens = input_tokens + output_tokens
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
    }


def estimate_agentic_model_call_count(*, agent_state: dict[str, Any], answer: str) -> int:
    agent_io = list(agent_state.get("agent_io_trace") or [])
    explicit_counts = [
        _token_int((trace.get("output") or {}).get("llm_call_count"))
        for trace in agent_io
        if isinstance(trace, dict)
        and isinstance(trace.get("output"), dict)
        and "llm_call_count" in trace["output"]
    ]
    if explicit_counts:
        return sum(explicit_counts)
    traces = list(agent_state.get("node_traces") or [])
    traced_llm_nodes = {
        str(trace.get("node"))
        for trace in traces
        if isinstance(trace, dict)
        and str(trace.get("node")) in {"query_understanding", "evidence_answer", "critic"}
    }
    if traced_llm_nodes:
        return max(1, len(traced_llm_nodes))
    count = 0
    if answer and not agent_state.get("needs_clarification"):
        count += 1
    if agent_state.get("reflection_attempt_count"):
        count += max(1, _token_int(agent_state.get("reflection_attempt_count")))
    query_plan = dict(agent_state.get("query_plan") or {})
    if query_plan.get("decision_source") == "model":
        count += 1
    count += _token_int(agent_state.get("revision_count"))
    return max(1, count)


def _agentic_trace_text(agent_state: dict[str, Any]) -> str:
    parts: list[str] = []
    for retrieval in list(agent_state.get("retrieval_trace") or []):
        if not isinstance(retrieval, dict):
            continue
        for candidate in list(retrieval.get("candidates") or []):
            if not isinstance(candidate, dict):
                continue
            parts.append(str(candidate.get("title") or ""))
            parts.append(str(candidate.get("section_title") or ""))
            parts.append(str(candidate.get("content") or ""))
    return " ".join(part for part in parts if part)


def _compact_json(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    except TypeError:
        return str(value)


def accepted_citation_contexts(citations: list[dict[str, Any]]) -> list[str]:
    """Return only evidence exposed as final citations, in citation order."""

    contexts: list[str] = []
    seen: set[str] = set()
    for citation in citations:
        snippet = str(citation.get("snippet") or "").strip()
        if not snippet or snippet in seen:
            continue
        contexts.append(snippet)
        seen.add(snippet)
    return contexts


def evaluation_retrieved_contexts(
    *,
    system: str,
    citations: list[dict[str, Any]],
    agent_state: dict[str, Any],
) -> list[str]:
    """Build the context list used by retrieval metrics.

    Runtime citations stay strict. For Agentic RAG evaluation, the final answer
    can cite fewer passages than the retrieval step actually surfaced, so RAGAS
    should see the accepted citations plus the best non-rejected trace
    candidates up to the normal public citation budget.
    """

    contexts = accepted_citation_contexts(citations)
    if system != SYSTEM_AGENTIC_RAG:
        return contexts

    target_count = max(len(contexts), settings.public_citation_top_k)
    if len(contexts) >= target_count:
        return contexts

    seen = set(contexts)
    for context in agentic_trace_candidate_contexts(agent_state):
        if context in seen:
            continue
        contexts.append(context)
        seen.add(context)
        if len(contexts) >= target_count:
            break
    return contexts


def agentic_trace_candidate_contexts(agent_state: dict[str, Any]) -> list[str]:
    contexts: list[str] = []
    for retrieval in list(agent_state.get("retrieval_trace") or []):
        if not isinstance(retrieval, dict):
            continue
        for candidate in list(retrieval.get("candidates") or []):
            if not isinstance(candidate, dict):
                continue
            candidate_dict = dict(candidate)
            status = str(candidate_dict.get("evidence_status") or "").lower()
            if status in {"accepted", "rejected"}:
                continue
            content = str(candidate_dict.get("content") or "").strip()
            if content:
                contexts.append(content)
    return contexts


def retrieval_diagnostics(
    *,
    case: EvaluationCase,
    retrieval_trace: list[dict[str, Any]],
    retrieved_contexts: list[str],
) -> dict[str, Any]:
    """Summarize where gold evidence appears in the agentic retrieval pipeline."""

    if not case.gold_sources:
        return {"gold_source_count": 0, "gold_sources": []}

    candidates = [
        dict(candidate)
        for retrieval in retrieval_trace
        if isinstance(retrieval, dict)
        for candidate in list(retrieval.get("candidates") or [])
        if isinstance(candidate, dict)
    ]
    context_text = "\n".join(retrieved_contexts)
    rows = []
    for source in case.gold_sources:
        matched_candidates = [
            candidate
            for candidate in candidates
            if _gold_source_matches_candidate(source=source, candidate=candidate)
        ]
        rows.append(
            {
                "url": source.url,
                "title": source.title,
                "supporting_snippet": source.supporting_snippet,
                "in_retrieval_candidates": bool(matched_candidates),
                "selected_by_evidence_selector": any(
                    bool(candidate.get("selected_for_evidence_review")) for candidate in matched_candidates
                ),
                "accepted": any(str(candidate.get("evidence_status") or "").lower() == "accepted" for candidate in matched_candidates),
                "rejected": any(str(candidate.get("evidence_status") or "").lower() == "rejected" for candidate in matched_candidates),
                "in_ragas_contexts": _gold_source_matches_text(source=source, text=context_text),
                "candidate_statuses": sorted(
                    {
                        str(candidate.get("evidence_status") or "unknown")
                        for candidate in matched_candidates
                    }
                ),
            }
        )
    return {
        "gold_source_count": len(case.gold_sources),
        "gold_sources": rows,
    }


def _gold_source_matches_candidate(*, source: GoldSource, candidate: dict[str, Any]) -> bool:
    candidate_url = str(candidate.get("url") or "")
    if source.url and _normalize_url(source.url) == _normalize_url(candidate_url):
        return True
    candidate_text = " ".join(
        str(candidate.get(key) or "")
        for key in ["title", "section_title", "content"]
    )
    return _gold_source_matches_text(source=source, text=candidate_text)


def _gold_source_matches_text(*, source: GoldSource, text: str) -> bool:
    if not text:
        return False
    normalized_text = _normalize_text(text)
    if source.supporting_snippet and _normalize_text(source.supporting_snippet) in normalized_text:
        return True
    return bool(source.title and _normalize_text(source.title) in normalized_text)


def _normalize_url(url: str) -> str:
    return url.rstrip("/").lower()


def _normalize_text(text: str) -> str:
    return " ".join(text.lower().split())


def error_record(*, case: EvaluationCase, system: str, started: float, error: Exception) -> dict[str, Any]:
    return base_record(
        case=case,
        system=system,
        answer="",
        latency_ms=elapsed_ms(started),
        citations=[],
        retrieval_count=0,
        agent_state={"mode": system},
        error=repr(error),
    )


def elapsed_ms(started: float) -> int:
    return int((time.perf_counter() - started) * 1000)


def approximate_tokens(text: str) -> int:
    return max(1, round(len(text.split()) * 1.3)) if text else 0


def sanitize_for_export(value: Any) -> Any:
    if isinstance(value, str):
        return repair_common_mojibake(value)
    if isinstance(value, list):
        return [sanitize_for_export(item) for item in value]
    if isinstance(value, dict):
        return {key: sanitize_for_export(item) for key, item in value.items()}
    return value


def repair_common_mojibake(text: str) -> str:
    replacements = {
        "拢": "£",
        "Â£": "£",
        "â€™": "’",
        "â€˜": "‘",
        "â€œ": "“",
        "â€": "”",
        "鈥檚": "’s",
        "鈥檙": "’r",
        "鈥檛": "’t",
        "鈥檝": "’v",
        "鈥檒": "’l",
        "鈥檇": "’d",
        "鈥檓": "’m",
    }
    repaired = text
    for bad, good in replacements.items():
        repaired = repaired.replace(bad, good)
    return repaired


