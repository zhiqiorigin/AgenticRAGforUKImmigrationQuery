from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.agent.service import get_agent_service
from app.core.llm.service import get_llm_service
from app.core.rag.service import get_rag_service
from app.database import SessionLocal

SYSTEM_LLM_BASELINE = "llm_baseline"
SYSTEM_RAG_BASELINE = "rag_baseline"
SYSTEM_AGENTIC_RAG = "agentic_rag"
SYSTEMS = [SYSTEM_LLM_BASELINE, SYSTEM_RAG_BASELINE, SYSTEM_AGENTIC_RAG]


DEFAULT_CASES_PATH = Path(__file__).parent / "cases" / "agentic_rag_smoke.jsonl"
DEFAULT_GENERATION_OUTPUT_DIR = Path(__file__).parent / "results" / "system_outputs"
DEFAULT_EVALUATION_OUTPUT_DIR = Path(__file__).parent / "results" / "scored_outputs"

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
class EvaluationCase:
    id: str
    question: str
    category: str | None = None
    intent: str | None = None
    difficulty: str | None = None
    tags: list[str] = field(default_factory=list)
    requires_clarification: bool = False
    required_facts: list[str] = field(default_factory=list)
    gold_answer_points: list[str] = field(default_factory=list)
    gold_sources: list[GoldSource] = field(default_factory=list)
    acceptable_answer_type: str = "direct_answer"
    expected_tool: str | None = None
    notes: str = ""

    @classmethod
    def from_raw(cls, raw: dict[str, Any], *, fallback_id: str) -> "EvaluationCase":
        question = raw.get("question")
        if not question and raw.get("turns"):
            question = raw["turns"][-1]["question"]
        if not question:
            raise ValueError(f"Evaluation case {fallback_id} has no question")

        return cls(
            id=str(raw.get("id") or fallback_id),
            question=str(question),
            category=raw.get("category") or raw.get("expected_category"),
            intent=raw.get("intent") or raw.get("expected_intent"),
            difficulty=raw.get("difficulty"),
            tags=list(raw.get("tags") or []),
            requires_clarification=bool(
                raw.get("requires_clarification", raw.get("expected_needs_clarification", False))
            ),
            required_facts=list(raw.get("required_facts") or raw.get("expected_missing_fact_contains") or []),
            gold_answer_points=list(raw.get("gold_answer_points") or raw.get("expected_answer_contains") or []),
            gold_sources=[GoldSource.from_raw(item) for item in raw.get("gold_sources", [])],
            acceptable_answer_type=str(raw.get("acceptable_answer_type") or "direct_answer"),
            expected_tool=raw.get("expected_tool") or raw.get("expected_selected_tool"),
            notes=str(raw.get("notes") or ""),
        )

    def to_json(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "question": self.question,
            "category": self.category,
            "intent": self.intent,
            "difficulty": self.difficulty,
            "tags": self.tags,
            "requires_clarification": self.requires_clarification,
            "required_facts": self.required_facts,
            "gold_answer_points": self.gold_answer_points,
            "gold_sources": [source.__dict__ for source in self.gold_sources],
            "acceptable_answer_type": self.acceptable_answer_type,
            "expected_tool": self.expected_tool,
            "notes": self.notes,
        }


def load_cases(path: Path, *, limit: int | None = None) -> list[EvaluationCase]:
    cases: list[EvaluationCase] = []
    with path.open("r", encoding="utf-8") as file:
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
) -> list[dict[str, Any]]:
    llm_service = get_llm_service() if SYSTEM_LLM_BASELINE in systems else None
    rag_service = get_rag_service() if SYSTEM_RAG_BASELINE in systems else None
    agent_service = get_agent_service() if SYSTEM_AGENTIC_RAG in systems else None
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
) -> Path:
    cases = load_cases(cases_path, limit=limit)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = output_dir / timestamp
    records = await generate_system_outputs(
        cases=cases,
        systems=systems,
        top_k=top_k,
        knowledge_base_id=knowledge_base_id,
        rag_category_mode=rag_category_mode,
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
            "systems": systems,
        },
    )
    return run_dir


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
) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        response = await agent_service.query(
            db=db,
            question=case.question,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=case.category,
        )
        response_dict = response.model_dump(mode="json")
        return base_record(
            case=case,
            system=SYSTEM_AGENTIC_RAG,
            answer=response_dict["answer"],
            latency_ms=elapsed_ms(started),
            citations=response_dict.get("citations", []),
            retrieval_count=response_dict.get("retrieval_count", 0),
            agent_state=response_dict.get("agent_state", {}),
            error=None,
        )
    except Exception as exc:  # noqa: BLE001
        return error_record(case=case, system=SYSTEM_AGENTIC_RAG, started=started, error=exc)


def build_llm_prompt(case: EvaluationCase) -> str:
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
    return {
        "case_id": case.id,
        "system": system,
        "question": case.question,
        "category": case.category,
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
        "agent_state": agent_state,
        "latency_ms": latency_ms,
        "input_tokens": None,
        "output_tokens": approximate_tokens(answer),
        "estimated_cost": None,
        "error": error,
    }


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
        "note": "This directory stores expensive system outputs only. Re-run score_outputs.py to change metrics without regenerating answers.",
    }

    (output_dir / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    (output_dir / "dataset.json").write_text(
        json.dumps([case.to_json() for case in cases], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "raw_outputs.json").write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    with (output_dir / "raw_outputs.jsonl").open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")


