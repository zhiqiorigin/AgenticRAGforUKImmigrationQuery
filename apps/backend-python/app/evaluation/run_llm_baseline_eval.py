from __future__ import annotations

import argparse
import asyncio
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from app.core.llm.service import get_llm_service
from app.evaluation.case_filters import filter_cases_by_turn_mode
from app.evaluation.common import (
    DEFAULT_CASES_PATH,
    DEFAULT_OUTPUT_DIR,
    evaluate_response,
    load_cases,
)
from app.schemas.chat import AgentState, RAGQueryResponse


LLM_BASELINE_SYSTEM_PROMPT = """You are a helpful assistant answering UK immigration questions.

Answer from your general knowledge only. You do not have access to GOV.UK retrieval tools, structured fee rules, citations, or an agentic clarification system.
If the user's circumstances are missing, ask for the missing details instead of guessing. If you are unsure, say so clearly.
Keep the answer concise, no more than 180 words.
This is information support, not formal legal advice."""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run direct LLM-only baseline evaluation without RAG or agent tools."
    )
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES_PATH)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR / "llm_baseline")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--include-multi-turn",
        action="store_true",
        help="Include multi-turn cases. By default only single-turn cases are evaluated.",
    )
    parser.add_argument("--system-prompt", default=LLM_BASELINE_SYSTEM_PROMPT)
    return parser.parse_args()


async def run_eval(
    cases: list[dict[str, Any]],
    system_prompt: str,
) -> list[dict[str, Any]]:
    llm_service = get_llm_service()
    results: list[dict[str, Any]] = []

    for case in cases:
        result = await run_case(case=case, llm_service=llm_service, system_prompt=system_prompt)
        results.append(result)
        status = "PASS" if result["passed"] else "FAIL"
        print(f"{status} llm     {case['id']} ({result['latency_ms']} ms)")

    return results


async def run_case(case: dict[str, Any], llm_service: Any, system_prompt: str) -> dict[str, Any]:
    if case.get("turns"):
        return await run_multi_turn_case(case=case, llm_service=llm_service, system_prompt=system_prompt)
    return await run_single_turn_case(
        case=case,
        question=case["question"],
        llm_service=llm_service,
        system_prompt=system_prompt,
    )


async def run_single_turn_case(
    case: dict[str, Any],
    question: str,
    llm_service: Any,
    system_prompt: str,
    prior_messages: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        prompt = build_llm_prompt(question=question, prior_messages=prior_messages or [])
        answer = await llm_service.generate(prompt=prompt, system_prompt=system_prompt)
        latency_ms = int((time.perf_counter() - started) * 1000)
        response = RAGQueryResponse(
            question=question,
            answer=answer,
            citations=[],
            retrieval_count=0,
            agent_state=AgentState(mode="llm_baseline"),
        ).model_dump(mode="json")
        checks = evaluate_response(case, response)
        return {
            "case_id": case["id"],
            "mode": "llm_baseline",
            "turn_count": 1,
            "conversation_id": None,
            "question": question,
            "tags": case.get("tags", []),
            "notes": case.get("notes", ""),
            "latency_ms": latency_ms,
            "answer": answer,
            "answer_length": len(answer),
            "retrieval_count": 0,
            "citation_count": 0,
            "citations": [],
            "agent_state": response["agent_state"],
            "checks": checks,
            "passed": all(check["passed"] for check in checks.values()),
            "error": None,
        }
    except Exception as exc:  # noqa: BLE001 - evaluation should keep running.
        latency_ms = int((time.perf_counter() - started) * 1000)
        return error_result(case=case, question=question, latency_ms=latency_ms, error=exc)


async def run_multi_turn_case(case: dict[str, Any], llm_service: Any, system_prompt: str) -> dict[str, Any]:
    started = time.perf_counter()
    prior_messages: list[dict[str, str]] = []
    turn_results: list[dict[str, Any]] = []
    try:
        for index, turn in enumerate(case["turns"], start=1):
            turn_case = {
                "id": f"{case['id']}_turn_{index}",
                "tags": case.get("tags", []),
                "notes": case.get("notes", ""),
                **turn,
            }
            result = await run_single_turn_case(
                case=turn_case,
                question=turn["question"],
                llm_service=llm_service,
                system_prompt=system_prompt,
                prior_messages=prior_messages,
            )
            result["turn_index"] = index
            turn_results.append(result)
            prior_messages.append({"role": "user", "content": turn["question"]})
            prior_messages.append({"role": "assistant", "content": result["answer"]})

        latency_ms = int((time.perf_counter() - started) * 1000)
        final_turn = turn_results[-1]
        final_response = {
            "answer": final_turn["answer"],
            "citations": [],
            "retrieval_count": 0,
            "agent_state": final_turn["agent_state"],
            "conversation_id": None,
        }
        checks = evaluate_response(case, final_response)
        checks["turn_count"] = {
            "passed": len(turn_results) == int(case.get("expected_turn_count", len(case["turns"]))),
            "expected": int(case.get("expected_turn_count", len(case["turns"]))),
            "actual": len(turn_results),
        }
        checks["turn_sequence"] = {
            "passed": all(turn["passed"] for turn in turn_results),
            "expected": "all turn-level checks pass",
            "actual": [turn["passed"] for turn in turn_results],
        }
        return {
            "case_id": case["id"],
            "mode": "llm_baseline",
            "turn_count": len(turn_results),
            "conversation_id": None,
            "question": final_turn["question"],
            "tags": case.get("tags", []),
            "notes": case.get("notes", ""),
            "latency_ms": latency_ms,
            "answer": final_turn["answer"],
            "answer_length": final_turn["answer_length"],
            "retrieval_count": 0,
            "citation_count": 0,
            "citations": [],
            "agent_state": final_turn["agent_state"],
            "turns": turn_results,
            "checks": checks,
            "passed": all(check["passed"] for check in checks.values()),
            "error": None,
        }
    except Exception as exc:  # noqa: BLE001 - evaluation should keep running.
        latency_ms = int((time.perf_counter() - started) * 1000)
        return error_result(case=case, question=case["turns"][-1]["question"], latency_ms=latency_ms, error=exc)


def build_llm_prompt(question: str, prior_messages: list[dict[str, str]]) -> str:
    if not prior_messages:
        return f"User question:\n{question}\n\nAnswer:"

    transcript = "\n".join(
        f"{message['role'].title()}: {message['content']}" for message in prior_messages
    )
    return f"""Conversation so far:
{transcript}

Latest user question:
{question}

Answer:"""


def error_result(case: dict[str, Any], question: str, latency_ms: int, error: Exception) -> dict[str, Any]:
    return {
        "case_id": case["id"],
        "mode": "llm_baseline",
        "turn_count": 1,
        "conversation_id": None,
        "question": question,
        "tags": case.get("tags", []),
        "notes": case.get("notes", ""),
        "latency_ms": latency_ms,
        "answer": "",
        "answer_length": 0,
        "retrieval_count": 0,
        "citation_count": 0,
        "citations": [],
        "agent_state": {"mode": "llm_baseline"},
        "checks": {
            "runtime": {
                "passed": False,
                "expected": "no exception",
                "actual": repr(error),
            }
        },
        "passed": False,
        "error": repr(error),
    }


def summarize_llm(results: list[dict[str, Any]]) -> dict[str, Any]:
    from app.evaluation.common import summarize

    return summarize(results)


def write_outputs(results: list[dict[str, Any]], summary: dict[str, Any], output_dir: Path) -> None:
    from app.evaluation.common import write_outputs as write_standard_outputs

    write_standard_outputs(results, summary, output_dir)
    write_readable_answers(results, output_dir / "answers.md")


def write_readable_answers(results: list[dict[str, Any]], path: Path) -> None:
    lines = ["# LLM Baseline Answers", ""]
    for result in results:
        lines.extend(
            [
                f"## {result['case_id']}",
                "",
                f"- passed: {result['passed']}",
                f"- latency_ms: {result['latency_ms']}",
                "",
                "**Question**",
                "",
                result["question"],
                "",
                "**Answer**",
                "",
                result["answer"] or "(empty)",
                "",
            ]
        )
    path.write_text("\n".join(lines), encoding="utf-8")


async def async_main() -> None:
    args = parse_args()
    cases = filter_cases_by_turn_mode(load_cases(args.cases), args.include_multi_turn)
    if args.limit:
        cases = cases[: args.limit]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = args.output_dir / timestamp

    print(f"Loaded {len(cases)} cases from {args.cases}")
    print(f"Case mode: {'single + multi-turn' if args.include_multi_turn else 'single-turn only'}")
    print("Running mode: llm_baseline")
    print("Calling the base LLM directly; no RAG retrieval or agent tools are used.")

    results = await run_eval(cases=cases, system_prompt=args.system_prompt)
    summary = summarize_llm(results)
    write_outputs(results, summary, output_dir)

    mode_summary = summary["by_mode"]["llm_baseline"]
    print("\nSummary")
    print(
        f"- llm_baseline: pass_rate={mode_summary['pass_rate']}, "
        f"passed={mode_summary['passed']}/{mode_summary['cases']}, "
        f"avg_latency_ms={mode_summary['avg_latency_ms']}, "
        f"wrong_fee_rate={mode_summary['wrong_fee_rate']}"
    )
    print(f"\nWrote evaluation outputs to: {output_dir}")


def main() -> None:
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
