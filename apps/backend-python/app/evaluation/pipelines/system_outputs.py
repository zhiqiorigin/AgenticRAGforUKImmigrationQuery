from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.config import settings
from app.core.agent_v2.service import get_agent_v2_service
from app.core.llm.service import get_llm_service
from app.core.rag.service import get_rag_service
from app.database import SessionLocal
from app.evaluation.run_artifacts import prepare_run_directory
from app.evaluation.thesis_config import runtime_provenance

SYSTEM_LLM_BASELINE = "llm_baseline"
SYSTEM_RAG_BASELINE = "rag_baseline"
SYSTEM_AGENTIC_RAG = "agentic_rag"
SYSTEMS = [SYSTEM_LLM_BASELINE, SYSTEM_RAG_BASELINE, SYSTEM_AGENTIC_RAG]


EVALUATION_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CASES_PATH = EVALUATION_DIR / "cases" / "agentic_rag_smoke.jsonl"
DEFAULT_GENERATION_OUTPUT_DIR = EVALUATION_DIR / "results" / "system_outputs"
DEFAULT_EVALUATION_OUTPUT_DIR = EVALUATION_DIR / "results" / "scored_outputs"
DEFAULT_RUN_ID = "current"
TIMESTAMP_RUN_ID = "timestamp"

LLM_BASELINE_SYSTEM_PROMPT = """You answer UK immigration questions from general model knowledge only.
You do not have access to GOV.UK retrieval, structured rules, citations, or agent tools.
If important user facts are missing, ask a clarification question instead of guessing.
If you are unsure, say so clearly. Keep the answer concise."""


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
            expected_tool=raw.get("expected_tool") or raw.get("expected_selected_tool"),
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
    expected_reflection_verdict: str | None = None
    expected_next_action: str | None = None
    expected_section_path: list[str] = field(default_factory=list)
    expected_carried_facts: dict[str, Any] = field(default_factory=dict)
    turns: list[EvaluationTurn] = field(default_factory=list)
    notes: str = ""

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
            expected_tool=raw.get("expected_tool") or raw.get("expected_selected_tool") or final_turn.get("expected_selected_tool"),
            expected_reflection_verdict=raw.get("expected_reflection_verdict")
            or final_turn.get("expected_reflection_verdict"),
            expected_next_action=raw.get("expected_next_action") or final_turn.get("expected_next_action"),
            expected_section_path=list(raw.get("expected_section_path") or []),
            expected_carried_facts=dict(raw.get("expected_carried_facts") or {}),
            turns=turns,
            notes=str(raw.get("notes") or ""),
        )

    def to_json(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "question": self.question,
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
            "expected_reflection_verdict": self.expected_reflection_verdict,
            "expected_next_action": self.expected_next_action,
            "expected_section_path": self.expected_section_path,
            "expected_carried_facts": self.expected_carried_facts,
            "turns": [turn.to_json() for turn in self.turns],
            "notes": self.notes,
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
    rag_service = get_rag_service() if SYSTEM_RAG_BASELINE in systems else None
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


async def generate_and_write_outputs(
    *,
    cases_path: Path,
    output_dir: Path,
    systems: list[str],
    top_k: int,
    knowledge_base_id: str | None,
    limit: int | None,
    rag_category_mode: str,
    agent_category_mode: str = "none",
    run_id: str = DEFAULT_RUN_ID,
) -> Path:
    cases = load_cases(cases_path, limit=limit)
    run_dir = output_dir / resolve_run_id(run_id)
    prepare_run_directory(run_dir)
    records = await generate_system_outputs(
        cases=cases,
        systems=systems,
        top_k=top_k,
        knowledge_base_id=knowledge_base_id,
        rag_category_mode=rag_category_mode,
        agent_category_mode=agent_category_mode,
    )
    write_generation_outputs(
        cases=cases,
        records=records,
        output_dir=run_dir,
        config={
            "cases_path": str(cases_path),
            "top_k": top_k,
            "knowledge_base_id": knowledge_base_id,
            "rag_category_mode": rag_category_mode,
            "agent_category_mode": agent_category_mode,
            "systems": systems,
            "run_id": run_dir.name,
            "provenance": runtime_provenance(),
        },
    )
    return run_dir


def resolve_run_id(run_id: str) -> str:
    normalized = run_id.strip()
    if not normalized:
        raise ValueError("run_id cannot be empty")
    if normalized == TIMESTAMP_RUN_ID:
        return datetime.now().strftime("%Y%m%d_%H%M%S")
    if Path(normalized).name != normalized:
        raise ValueError("run_id must be a single directory name")
    return normalized


def default_run_id_from_path(path: Path) -> str:
    """Use the input file or directory name as a stable evaluation output name."""

    return path.stem if path.suffix else path.name


async def run_llm_baseline(*, case: EvaluationCase, llm_service: Any) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        answer = await llm_service.generate(
            prompt=build_llm_prompt(case),
            system_prompt=LLM_BASELINE_SYSTEM_PROMPT,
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
) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        category = case.category if rag_category_mode == "expected" else None
        response = await rag_service.query(
            db=db,
            question=case.question,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=category,
        )
        response_dict = response.model_dump(mode="json")
        return base_record(
            case=case,
            system=SYSTEM_RAG_BASELINE,
            answer=response_dict["answer"],
            latency_ms=elapsed_ms(started),
            citations=response_dict.get("citations", []),
            retrieval_count=response_dict.get("retrieval_count", 0),
            agent_state=response_dict.get("agent_state", {}),
            error=None,
        )
    except Exception as exc:  # noqa: BLE001
        return error_record(case=case, system=SYSTEM_RAG_BASELINE, started=started, error=exc)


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
    retrieved_contexts = evaluation_retrieved_contexts(
        system=system,
        citations=citations,
        agent_state=agent_state,
    )
    visible_output_tokens = approximate_tokens(answer)
    return sanitize_for_export(
        {
            "case_id": case.id,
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
            "answer": answer,
            "answer_length": len(answer),
            "citations": citations,
            "citation_count": len(citations),
            "retrieval_count": retrieval_count,
            "retrieval_trace": retrieval_trace,
            "retrieved_contexts": retrieved_contexts,
            "agent_state": agent_state,
            "latency_ms": latency_ms,
            "input_tokens": token_usage.get("input_tokens"),
            "output_tokens": visible_output_tokens,
            "agent_input_tokens": token_usage.get("input_tokens"),
            "agent_output_tokens": token_usage.get("output_tokens"),
            "agent_total_tokens": token_usage.get("total_tokens"),
            "total_tokens": token_usage.get("total_tokens"),
            "estimated_cost": None,
            "generator_provider": settings.llm_provider,
            "generator_model": settings.llm_model,
            "embedding_provider": settings.embedding_provider,
            "embedding_model": settings.embedding_model,
            "error": error,
        }
    )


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


def write_generation_outputs(
    *,
    cases: list[EvaluationCase],
    records: list[dict[str, Any]],
    output_dir: Path,
    config: dict[str, Any],
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    config = {
        **config,
        "generated_at": datetime.now(UTC).isoformat(),
        "systems": sorted({record["system"] for record in records}),
        "case_count": len(cases),
        "stage": "system_output_generation",
        "note": "Frozen system answers. Re-run the evaluation phase to change metrics without regenerating answers.",
    }

    (output_dir / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    (output_dir / "dataset.json").write_text(
        json.dumps([case.to_json() for case in cases], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "raw_outputs.json").write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")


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


