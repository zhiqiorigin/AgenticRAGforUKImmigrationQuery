from __future__ import annotations

import argparse
import asyncio
import csv
import html
import json
import re
import statistics
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.core.agent.service import get_agent_service
from app.core.rag.service import get_rag_service
from app.database import SessionLocal


DEFAULT_CASES_PATH = Path(__file__).parent / "cases" / "agentic_rag_smoke.jsonl"
DEFAULT_OUTPUT_DIR = Path(__file__).parent / "results"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Run direct Python evaluation for Standard RAG and Agentic RAG. "
            "This does not call FastAPI endpoints."
        )
    )
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES_PATH)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--modes", default="rag,agentic", help="Comma-separated: rag,agentic")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--knowledge-base-id", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--rag-category-mode",
        choices=["none", "expected"],
        default="none",
        help="Use no category for standard RAG, or use expected_category as a filtered baseline.",
    )
    return parser.parse_args()


def load_cases(path: Path, limit: int | None = None) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            case = json.loads(stripped)
            case.setdefault("id", f"case_{line_number}")
            case.setdefault("tags", [])
            cases.append(case)
            if limit and len(cases) >= limit:
                break
    return cases


async def run_eval(
    cases: list[dict[str, Any]],
    modes: list[str],
    top_k: int,
    knowledge_base_id: str | None,
    rag_category_mode: str,
) -> list[dict[str, Any]]:
    rag_service = get_rag_service()
    agent_service = get_agent_service()
    results: list[dict[str, Any]] = []

    db = SessionLocal()
    try:
        for case in cases:
            for mode in modes:
                result = await run_single_case(
                    db=db,
                    case=case,
                    mode=mode,
                    rag_service=rag_service,
                    agent_service=agent_service,
                    top_k=top_k,
                    knowledge_base_id=knowledge_base_id,
                    rag_category_mode=rag_category_mode,
                )
                results.append(result)
                status = "PASS" if result["passed"] else "FAIL"
                print(f"{status} {mode:7s} {case['id']} ({result['latency_ms']} ms)")
    finally:
        db.close()

    return results


async def run_single_case(
    db: Session,
    case: dict[str, Any],
    mode: str,
    rag_service: Any,
    agent_service: Any,
    top_k: int,
    knowledge_base_id: str | None,
    rag_category_mode: str,
) -> dict[str, Any]:
    if case.get("turns"):
        return await run_multi_turn_case(
            db=db,
            case=case,
            mode=mode,
            rag_service=rag_service,
            agent_service=agent_service,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            rag_category_mode=rag_category_mode,
        )

    started = time.perf_counter()
    question = case["question"]
    category = None
    if mode == "rag" and rag_category_mode == "expected":
        category = case.get("expected_category")

    try:
        if mode == "rag":
            response = await rag_service.query(
                db=db,
                question=question,
                top_k=top_k,
                knowledge_base_id=knowledge_base_id,
                category=category,
            )
        elif mode == "agentic":
            response = await agent_service.query(
                db=db,
                question=question,
                top_k=top_k,
                knowledge_base_id=knowledge_base_id,
            )
        else:
            raise ValueError(f"Unsupported mode: {mode}")

        latency_ms = int((time.perf_counter() - started) * 1000)
        response_dict = response.model_dump(mode="json")
        checks = evaluate_response(case, response_dict)
        return {
            "case_id": case["id"],
            "mode": mode,
            "turn_count": 1,
            "conversation_id": response_dict.get("conversation_id"),
            "question": question,
            "tags": case.get("tags", []),
            "notes": case.get("notes", ""),
            "latency_ms": latency_ms,
            "answer": response_dict["answer"],
            "answer_length": len(response_dict["answer"]),
            "retrieval_count": response_dict["retrieval_count"],
            "citation_count": len(response_dict["citations"]),
            "citations": response_dict["citations"],
            "agent_state": response_dict["agent_state"],
            "checks": checks,
            "passed": all(check["passed"] for check in checks.values()),
            "error": None,
        }
    except Exception as exc:  # noqa: BLE001 - evaluation should keep running.
        latency_ms = int((time.perf_counter() - started) * 1000)
        return {
            "case_id": case["id"],
            "mode": mode,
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
            "agent_state": {},
            "checks": {
                "runtime": {
                    "passed": False,
                    "expected": "no exception",
                    "actual": repr(exc),
                }
            },
            "passed": False,
            "error": repr(exc),
        }


async def run_multi_turn_case(
    db: Session,
    case: dict[str, Any],
    mode: str,
    rag_service: Any,
    agent_service: Any,
    top_k: int,
    knowledge_base_id: str | None,
    rag_category_mode: str,
) -> dict[str, Any]:
    started = time.perf_counter()
    conversation_id = case.get("conversation_id")
    turn_results: list[dict[str, Any]] = []

    try:
        for turn_index, turn in enumerate(case["turns"], start=1):
            turn_started = time.perf_counter()
            turn_question = turn["question"]
            category = None
            if mode == "rag" and rag_category_mode == "expected":
                category = turn.get("expected_category") or case.get("expected_category")

            if mode == "rag":
                response = await rag_service.query(
                    db=db,
                    question=turn_question,
                    top_k=top_k,
                    knowledge_base_id=knowledge_base_id,
                    category=category,
                )
            elif mode == "agentic":
                response = await agent_service.query(
                    db=db,
                    question=turn_question,
                    top_k=top_k,
                    knowledge_base_id=knowledge_base_id,
                    conversation_id=conversation_id,
                )
            else:
                raise ValueError(f"Unsupported mode: {mode}")

            response_dict = response.model_dump(mode="json")
            conversation_id = response_dict.get("conversation_id") or conversation_id
            turn_case = build_turn_case(case, turn, turn_index)
            turn_checks = evaluate_response(turn_case, response_dict)
            turn_results.append(
                {
                    "turn_index": turn_index,
                    "question": turn_question,
                    "latency_ms": int((time.perf_counter() - turn_started) * 1000),
                    "answer": response_dict["answer"],
                    "answer_length": len(response_dict["answer"]),
                    "retrieval_count": response_dict["retrieval_count"],
                    "citation_count": len(response_dict["citations"]),
                    "citations": response_dict["citations"],
                    "agent_state": response_dict["agent_state"],
                    "conversation_id": response_dict.get("conversation_id"),
                    "checks": turn_checks,
                    "passed": all(check["passed"] for check in turn_checks.values()),
                }
            )

        latency_ms = int((time.perf_counter() - started) * 1000)
        final_turn = turn_results[-1]
        checks = evaluate_response(case, response_from_turn(final_turn))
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
            "mode": mode,
            "turn_count": len(turn_results),
            "conversation_id": conversation_id,
            "question": final_turn["question"],
            "tags": case.get("tags", []),
            "notes": case.get("notes", ""),
            "latency_ms": latency_ms,
            "answer": final_turn["answer"],
            "answer_length": final_turn["answer_length"],
            "retrieval_count": final_turn["retrieval_count"],
            "citation_count": final_turn["citation_count"],
            "citations": final_turn["citations"],
            "agent_state": final_turn["agent_state"],
            "turns": turn_results,
            "checks": checks,
            "passed": all(check["passed"] for check in checks.values()),
            "error": None,
        }
    except Exception as exc:  # noqa: BLE001 - evaluation should keep running.
        latency_ms = int((time.perf_counter() - started) * 1000)
        return {
            "case_id": case["id"],
            "mode": mode,
            "turn_count": len(turn_results),
            "conversation_id": conversation_id,
            "question": case["turns"][-1]["question"],
            "tags": case.get("tags", []),
            "notes": case.get("notes", ""),
            "latency_ms": latency_ms,
            "answer": "",
            "answer_length": 0,
            "retrieval_count": 0,
            "citation_count": 0,
            "citations": [],
            "agent_state": {},
            "turns": turn_results,
            "checks": {
                "runtime": {
                    "passed": False,
                    "expected": "no exception",
                    "actual": repr(exc),
                }
            },
            "passed": False,
            "error": repr(exc),
        }


def build_turn_case(case: dict[str, Any], turn: dict[str, Any], turn_index: int) -> dict[str, Any]:
    inherited_keys = {"tags", "notes", "expected_category", "expected_namespace"}
    turn_case = {key: value for key, value in case.items() if key in inherited_keys}
    turn_case.update(turn)
    turn_case["id"] = f"{case['id']}_turn_{turn_index}"
    turn_case.setdefault("tags", case.get("tags", []))
    return turn_case


def response_from_turn(turn: dict[str, Any]) -> dict[str, Any]:
    return {
        "answer": turn["answer"],
        "citations": turn["citations"],
        "retrieval_count": turn["retrieval_count"],
        "agent_state": turn["agent_state"],
        "conversation_id": turn.get("conversation_id"),
    }


def evaluate_response(case: dict[str, Any], response: dict[str, Any]) -> dict[str, dict[str, Any]]:
    checks: dict[str, dict[str, Any]] = {}
    answer = response.get("answer", "")
    answer_lower = answer.lower()
    citations = response.get("citations", [])
    agent_state = response.get("agent_state", {})
    selected_categories = agent_state.get("selected_categories") or []
    selected_namespace = agent_state.get("selected_namespace")
    missing_facts = agent_state.get("missing_facts") or []
    asked_missing_facts = agent_state.get("asked_missing_facts") or []
    asked_missing_fact_keys = agent_state.get("asked_missing_fact_keys") or []
    extracted_facts = agent_state.get("extracted_facts") or {}

    if "expected_category" in case:
        expected = case["expected_category"]
        checks["category"] = {
            "passed": expected in selected_categories,
            "expected": expected,
            "actual": selected_categories,
        }

    if "expected_namespace" in case and agent_state.get("mode") == "agentic":
        expected = case["expected_namespace"]
        checks["selected_namespace"] = {
            "passed": selected_namespace == expected,
            "expected": expected,
            "actual": selected_namespace,
        }

    if "expected_intent" in case:
        expected = case["expected_intent"]
        checks["intent"] = {
            "passed": agent_state.get("intent") == expected,
            "expected": expected,
            "actual": agent_state.get("intent"),
        }

    if "expected_selected_tool" in case:
        expected = case["expected_selected_tool"]
        checks["selected_tool"] = {
            "passed": agent_state.get("selected_tool") == expected,
            "expected": expected,
            "actual": agent_state.get("selected_tool"),
        }

    if "expected_verification_status" in case and agent_state.get("mode") == "agentic":
        expected = case["expected_verification_status"]
        checks["verification_status"] = {
            "passed": agent_state.get("verification_status") == expected,
            "expected": expected,
            "actual": agent_state.get("verification_status"),
        }

    if "expected_matched_rule_id" in case:
        expected = case["expected_matched_rule_id"]
        checks["matched_rule_id"] = {
            "passed": agent_state.get("matched_rule_id") == expected,
            "expected": expected,
            "actual": agent_state.get("matched_rule_id"),
        }

    if "expected_extracted_facts" in case:
        expected = case["expected_extracted_facts"]
        checks["extracted_facts"] = {
            "passed": all(extracted_facts.get(key) == value for key, value in expected.items()),
            "expected": expected,
            "actual": extracted_facts,
        }

    if "expected_needs_clarification" in case:
        expected = bool(case["expected_needs_clarification"])
        actual = bool(agent_state.get("needs_clarification", False))
        checks["clarification"] = {
            "passed": actual == expected,
            "expected": expected,
            "actual": actual,
        }

    if "expected_missing_fact_contains" in case:
        expected_terms = [term.lower() for term in case["expected_missing_fact_contains"]]
        actual_text = " ".join(missing_facts).lower()
        checks["missing_facts"] = {
            "passed": all(term in actual_text for term in expected_terms),
            "expected": expected_terms,
            "actual": missing_facts,
        }

    if "expected_asked_missing_fact_contains" in case:
        expected_terms = [term.lower() for term in case["expected_asked_missing_fact_contains"]]
        actual_text = " ".join(asked_missing_facts).lower()
        checks["asked_missing_facts"] = {
            "passed": all(term in actual_text for term in expected_terms),
            "expected": expected_terms,
            "actual": asked_missing_facts,
        }

    if "expected_asked_missing_fact_keys" in case:
        expected = case["expected_asked_missing_fact_keys"]
        checks["asked_missing_fact_keys"] = {
            "passed": all(key in asked_missing_fact_keys for key in expected),
            "expected": expected,
            "actual": asked_missing_fact_keys,
        }

    if "expected_next_question_contains" in case:
        expected_terms = [term.lower() for term in case["expected_next_question_contains"]]
        actual = agent_state.get("next_question") or ""
        checks["next_question"] = {
            "passed": all(term in actual.lower() for term in expected_terms),
            "expected": expected_terms,
            "actual": actual,
        }

    if "min_citations" in case:
        expected = int(case["min_citations"])
        checks["min_citations"] = {
            "passed": len(citations) >= expected,
            "expected": expected,
            "actual": len(citations),
        }

    if "expected_answer_contains" in case:
        expected_terms = [term.lower() for term in case["expected_answer_contains"]]
        checks["answer_contains"] = {
            "passed": all(term in answer_lower for term in expected_terms),
            "expected": expected_terms,
            "actual": shorten(answer),
        }

    if "expected_citation_url_contains" in case:
        expected_terms = [term.lower() for term in case["expected_citation_url_contains"]]
        actual_urls = [citation.get("url", "") for citation in citations]
        actual_text = " ".join(actual_urls).lower()
        checks["citation_url"] = {
            "passed": all(term in actual_text for term in expected_terms),
            "expected": expected_terms,
            "actual": actual_urls,
        }

    if "expected_citation_title_contains" in case:
        expected_terms = [term.lower() for term in case["expected_citation_title_contains"]]
        actual_titles = [citation.get("title", "") for citation in citations]
        actual_text = " ".join(actual_titles).lower()
        checks["citation_title"] = {
            "passed": all(term in actual_text for term in expected_terms),
            "expected": expected_terms,
            "actual": actual_titles,
        }

    add_answer_level_checks(case=case, checks=checks, answer=answer, citations=citations)

    if not checks:
        checks["recorded"] = {
            "passed": True,
            "expected": "response recorded",
            "actual": "response recorded",
        }

    return checks


def add_answer_level_checks(
    case: dict[str, Any],
    checks: dict[str, dict[str, Any]],
    answer: str,
    citations: list[dict[str, Any]],
) -> None:
    expected_clarification = case.get("expected_needs_clarification")
    content_checks: list[bool] = []
    quality_scores: list[float] = []

    if expected_clarification is not None:
        asks_clarification = answer_asks_for_clarification(answer)
        clarification_passed = asks_clarification == bool(expected_clarification)
        checks["answer_clarification_quality"] = {
            "passed": clarification_passed,
            "expected": "ask clarification" if expected_clarification else "answer directly",
            "actual": "asks clarification" if asks_clarification else "answers directly",
            "score": 1.0 if clarification_passed else 0.0,
        }
        content_checks.append(clarification_passed)
        quality_scores.append(1.0 if clarification_passed else 0.0)

        if expected_clarification:
            over_answer = answer_contains_policy_conclusion(answer)
            checks["over_answer"] = {
                "passed": not over_answer,
                "expected": "no policy conclusion before missing facts are known",
                "actual": shorten(answer),
                "score": 1.0 if not over_answer else 0.0,
            }
            content_checks.append(not over_answer)
            quality_scores.append(1.0 if not over_answer else 0.0)

    if "expected_answer_contains" in case:
        answer_contains_passed = checks.get("answer_contains", {}).get("passed", False)
        checks["answer_expected_content"] = {
            "passed": bool(answer_contains_passed),
            "expected": case["expected_answer_contains"],
            "actual": shorten(answer),
            "score": 1.0 if answer_contains_passed else 0.0,
        }
        content_checks.append(bool(answer_contains_passed))
        quality_scores.append(1.0 if answer_contains_passed else 0.0)

    if "fees" in case.get("tags", []) and "expected_answer_contains" in case:
        fee_passed = checks.get("answer_contains", {}).get("passed", False)
        exact_fee = expected_fee_values(case)
        actual_fee_values = extract_money_like_values(answer)
        fee_exactness_passed = all(value in actual_fee_values for value in exact_fee)
        checks["fee_value_accuracy"] = {
            "passed": bool(fee_passed),
            "expected": case["expected_answer_contains"],
            "actual": shorten(answer),
            "score": 1.0 if fee_passed else 0.0,
        }
        checks["fee_value_exactness"] = {
            "passed": fee_exactness_passed,
            "expected": exact_fee,
            "actual": actual_fee_values,
            "score": 1.0 if fee_exactness_passed else 0.0,
        }
        quality_scores.append(1.0 if fee_exactness_passed else 0.0)

    if content_checks:
        checks["content_correctness"] = {
            "passed": all(content_checks),
            "expected": "answer content matches the case expectation",
            "actual": shorten(answer),
            "score": sum(1.0 for passed in content_checks if passed) / len(content_checks),
        }

    grounding_checks: list[bool] = []
    if "min_citations" in case:
        grounding_checks.append(bool(checks.get("min_citations", {}).get("passed", False)))
    if "expected_citation_url_contains" in case:
        grounding_checks.append(bool(checks.get("citation_url", {}).get("passed", False)))
    if "expected_citation_title_contains" in case:
        grounding_checks.append(bool(checks.get("citation_title", {}).get("passed", False)))

    if grounding_checks:
        citation_precision = citation_precision_proxy(case, citations)
        checks["citation_support"] = {
            "passed": all(grounding_checks),
            "expected": "citations satisfy expected source constraints",
            "actual": [citation.get("url") or citation.get("title") for citation in citations],
            "score": sum(1.0 for passed in grounding_checks if passed) / len(grounding_checks),
        }
        checks["citation_precision_proxy"] = {
            "passed": citation_precision >= 0.5,
            "expected": "at least half of citations match expected URL/title/category constraints",
            "actual": citation_precision,
            "score": citation_precision,
        }
        quality_scores.append(citation_precision)

    quality_checks = list(content_checks)
    if grounding_checks:
        quality_checks.extend(grounding_checks)
    if quality_checks:
        checks["grounded_answer_quality"] = {
            "passed": all(quality_checks),
            "expected": "answer content is correct and supported when citations are required",
            "actual": shorten(answer),
            "score": sum(1.0 for passed in quality_checks if passed) / len(quality_checks),
        }

    unsupported_score = unsupported_risk_score(answer)
    checks["unsupported_risk_proxy"] = {
        "passed": unsupported_score >= 0.75,
        "expected": "avoid overconfident or high-risk unsupported policy claims",
        "actual": shorten(answer),
        "score": unsupported_score,
    }
    quality_scores.append(unsupported_score)

    concision_score = answer_concision_score(answer)
    checks["concision_score"] = {
        "passed": concision_score >= 0.75,
        "expected": "concise answer without unnecessary verbosity",
        "actual": len(answer.split()),
        "score": concision_score,
    }
    quality_scores.append(concision_score)

    directness_score = answer_directness_score(answer)
    checks["directness_score"] = {
        "passed": directness_score >= 0.75,
        "expected": "answer directly or clarify without excessive hedging",
        "actual": shorten(answer),
        "score": directness_score,
    }
    quality_scores.append(directness_score)

    if quality_scores:
        checks["automatic_answer_quality_score"] = {
            "passed": statistics.mean(quality_scores) >= 0.75,
            "expected": "mean score across answer-level automatic checks >= 0.75",
            "actual": round(statistics.mean(quality_scores), 4),
            "score": round(statistics.mean(quality_scores), 4),
        }

    strict_scores = strict_quality_components(checks)
    if strict_scores:
        strict_score = round(sum(strict_scores) / len(strict_scores), 4)
        checks["strict_automatic_quality_score"] = {
            "passed": strict_score >= 0.9,
            "expected": "strict mean score across answer quality, citation, risk, concision, and directness >= 0.9",
            "actual": strict_score,
            "score": strict_score,
        }


def answer_asks_for_clarification(answer: str) -> bool:
    normalized = answer.lower()
    clarification_markers = [
        "?",
        "need more information",
        "need a little more information",
        "please provide",
        "could you",
        "can you clarify",
        "before i can answer",
        "to answer this reliably",
        "more details",
        "which",
        "whether",
        "inside or outside",
    ]
    return any(marker in normalized for marker in clarification_markers)


def answer_contains_policy_conclusion(answer: str) -> bool:
    normalized = answer.lower()
    conclusion_markers = [
        "you can apply",
        "you are eligible",
        "you can visit",
        "the fee is",
        "costs",
        "gbp",
        "£",
        "you will need",
        "you must",
    ]
    return any(marker in normalized for marker in conclusion_markers)


def expected_fee_values(case: dict[str, Any]) -> list[str]:
    values: list[str] = []
    for term in case.get("expected_answer_contains", []):
        normalized = normalize_money_value(str(term))
        if normalized:
            values.append(normalized)
    return values


def extract_money_like_values(answer: str) -> list[str]:
    values = set()
    for match in re.findall(r"(?:£|gbp\s*)?(\d{1,3}(?:,\d{3})+|\d{3,5})(?:\.\d{2})?", answer.lower()):
        normalized = normalize_money_value(match)
        if normalized:
            values.add(normalized)
    return sorted(values)


def normalize_money_value(value: str) -> str:
    digits = re.sub(r"[^0-9]", "", value)
    return digits


def citation_precision_proxy(case: dict[str, Any], citations: list[dict[str, Any]]) -> float:
    if not citations:
        return 0.0
    expected_url_terms = [term.lower() for term in case.get("expected_citation_url_contains", [])]
    expected_title_terms = [term.lower() for term in case.get("expected_citation_title_contains", [])]
    expected_category = str(case.get("expected_category", "")).lower()
    matched = 0
    for citation in citations:
        url = str(citation.get("url", "")).lower()
        title = str(citation.get("title", "")).lower()
        category = str(citation.get("category", "")).lower()
        url_match = not expected_url_terms or any(term in url for term in expected_url_terms)
        title_match = not expected_title_terms or any(term in title for term in expected_title_terms)
        category_match = not expected_category or category == expected_category
        if url_match and title_match and category_match:
            matched += 1
    return round(matched / len(citations), 4)


def unsupported_risk_score(answer: str) -> float:
    normalized = answer.lower()
    high_risk_markers = [
        "guaranteed",
        "definitely eligible",
        "will be approved",
        "you will be granted",
        "no need to check",
        "legal advice",
    ]
    medium_risk_markers = [
        "certainly",
        "definitely",
        "always",
        "never",
    ]
    high_hits = sum(1 for marker in high_risk_markers if marker in normalized)
    medium_hits = sum(1 for marker in medium_risk_markers if marker in normalized)
    penalty = min(1.0, high_hits * 0.5 + medium_hits * 0.2)
    return round(1.0 - penalty, 4)


def answer_concision_score(answer: str) -> float:
    word_count = len(answer.split())
    if word_count == 0:
        return 0.0
    if word_count <= 140:
        return 1.0
    if word_count <= 220:
        return 0.75
    if word_count <= 320:
        return 0.5
    return 0.25


def answer_directness_score(answer: str) -> float:
    normalized = answer.lower()
    hedge_markers = [
        "it appears",
        "generally",
        "may be",
        "might be",
        "depending on",
        "not formal legal advice",
        "please check",
        "for the latest guidance",
    ]
    hits = sum(1 for marker in hedge_markers if marker in normalized)
    return round(max(0.0, 1.0 - hits * 0.08), 4)


def strict_quality_components(checks: dict[str, dict[str, Any]]) -> list[float]:
    names = [
        "content_correctness",
        "grounded_answer_quality",
        "citation_precision_proxy",
        "unsupported_risk_proxy",
        "concision_score",
        "directness_score",
    ]
    scores: list[float] = []
    for name in names:
        check = checks.get(name)
        if check and isinstance(check.get("score"), int | float):
            scores.append(float(check["score"]))
    return scores


def summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    summary: dict[str, Any] = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "total_results": len(results),
        "by_mode": {},
    }
    for mode in sorted({result["mode"] for result in results}):
        mode_results = [result for result in results if result["mode"] == mode]
        latencies = [result["latency_ms"] for result in mode_results]
        check_metrics = {
            "automatic_answer_quality_score": check_score(mode_results, "automatic_answer_quality_score"),
            "strict_automatic_quality_score": check_score(mode_results, "strict_automatic_quality_score"),
            "strict_automatic_quality_accuracy": check_accuracy(mode_results, "strict_automatic_quality_score"),
            "content_correctness_accuracy": check_accuracy(mode_results, "content_correctness"),
            "content_correctness_score": check_score(mode_results, "content_correctness"),
            "grounded_answer_quality_accuracy": check_accuracy(mode_results, "grounded_answer_quality"),
            "grounded_answer_quality_score": check_score(mode_results, "grounded_answer_quality"),
            "answer_clarification_quality_accuracy": check_accuracy(mode_results, "answer_clarification_quality"),
            "over_answer_accuracy": check_accuracy(mode_results, "over_answer"),
            "fee_value_accuracy": check_accuracy(mode_results, "fee_value_accuracy"),
            "fee_value_exactness_accuracy": check_accuracy(mode_results, "fee_value_exactness"),
            "fee_value_exactness_score": check_score(mode_results, "fee_value_exactness"),
            "citation_support_accuracy": check_accuracy(mode_results, "citation_support"),
            "citation_support_score": check_score(mode_results, "citation_support"),
            "citation_precision_proxy": check_score(mode_results, "citation_precision_proxy"),
            "unsupported_risk_proxy": check_score(mode_results, "unsupported_risk_proxy"),
            "concision_score": check_score(mode_results, "concision_score"),
            "directness_score": check_score(mode_results, "directness_score"),
            "category_accuracy": check_accuracy(mode_results, "category"),
            "intent_accuracy": check_accuracy(mode_results, "intent"),
            "namespace_accuracy": check_accuracy(mode_results, "selected_namespace"),
            "tool_selection_accuracy": check_accuracy(mode_results, "selected_tool"),
            "clarification_accuracy": check_accuracy(mode_results, "clarification"),
            "missing_facts_accuracy": check_accuracy(mode_results, "missing_facts"),
            "asked_missing_facts_accuracy": check_accuracy(mode_results, "asked_missing_facts"),
            "asked_missing_fact_keys_accuracy": check_accuracy(mode_results, "asked_missing_fact_keys"),
            "next_question_accuracy": check_accuracy(mode_results, "next_question"),
            "fact_extraction_accuracy": check_accuracy(mode_results, "extracted_facts"),
            "rule_match_accuracy": check_accuracy(mode_results, "matched_rule_id"),
            "verification_status_accuracy": check_accuracy(mode_results, "verification_status"),
            "min_citations_accuracy": check_accuracy(mode_results, "min_citations"),
            "citation_url_accuracy": check_accuracy(mode_results, "citation_url"),
            "citation_title_accuracy": check_accuracy(mode_results, "citation_title"),
            "answer_contains_accuracy": check_accuracy(mode_results, "answer_contains"),
            "turn_count_accuracy": check_accuracy(mode_results, "turn_count"),
            "turn_sequence_accuracy": check_accuracy(mode_results, "turn_sequence"),
        }
        fee_metrics = wrong_fee_metrics(mode_results)
        summary["by_mode"][mode] = {
            "cases": len(mode_results),
            "multi_turn_cases": sum(1 for result in mode_results if result.get("turn_count", 1) > 1),
            "passed": sum(1 for result in mode_results if result["passed"]),
            "failed": sum(1 for result in mode_results if not result["passed"]),
            "pass_rate": round(
                sum(1 for result in mode_results if result["passed"]) / max(len(mode_results), 1),
                4,
            ),
            "avg_latency_ms": round(statistics.mean(latencies), 2) if latencies else 0,
            "avg_citations": round(
                statistics.mean(result["citation_count"] for result in mode_results),
                2,
            )
            if mode_results
            else 0,
            "avg_turn_count": round(
                statistics.mean(result.get("turn_count", 1) for result in mode_results),
                2,
            )
            if mode_results
            else 0,
            "clarification_count": sum(
                1
                for result in mode_results
                if result.get("agent_state", {}).get("needs_clarification")
            ),
            "error_count": sum(1 for result in mode_results if result.get("error")),
            **check_metrics,
            **fee_metrics,
        }
    return summary


def check_accuracy(results: list[dict[str, Any]], check_name: str) -> dict[str, Any]:
    applicable = [result for result in results if check_name in result.get("checks", {})]
    passed = sum(1 for result in applicable if result["checks"][check_name]["passed"])
    total = len(applicable)
    return {
        "passed": passed,
        "total": total,
        "accuracy": round(passed / total, 4) if total else None,
    }


def check_score(results: list[dict[str, Any]], check_name: str) -> dict[str, Any]:
    scores = [
        result["checks"][check_name]["score"]
        for result in results
        if check_name in result.get("checks", {}) and "score" in result["checks"][check_name]
    ]
    return {
        "total": len(scores),
        "mean": round(statistics.mean(scores), 4) if scores else None,
    }


def wrong_fee_metrics(results: list[dict[str, Any]]) -> dict[str, Any]:
    fee_results = [
        result
        for result in results
        if "fees" in result.get("tags", []) and has_fee_answer_expectation(result)
    ]
    wrong = sum(1 for result in fee_results if fee_answer_failed(result))
    total = len(fee_results)
    return {
        "wrong_fee_cases": wrong,
        "fee_answer_cases": total,
        "wrong_fee_rate": round(wrong / total, 4) if total else None,
    }


def has_fee_answer_expectation(result: dict[str, Any]) -> bool:
    checks = result.get("checks", {})
    return any(name in checks for name in ["matched_rule_id", "answer_contains", "citation_url"])


def fee_answer_failed(result: dict[str, Any]) -> bool:
    checks = result.get("checks", {})
    relevant_names = ["matched_rule_id", "answer_contains", "citation_url"]
    relevant_checks = [checks[name] for name in relevant_names if name in checks]
    return bool(relevant_checks) and any(not check["passed"] for check in relevant_checks)


def write_outputs(results: list[dict[str, Any]], summary: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "results.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    write_csv(results, output_dir / "results.csv")
    write_summary_svg(summary, output_dir / "summary.svg")


def write_csv(results: list[dict[str, Any]], path: Path) -> None:
    fields = [
        "case_id",
        "mode",
        "passed",
        "turn_count",
        "conversation_id",
        "latency_ms",
        "citation_count",
        "retrieval_count",
        "needs_clarification",
        "selected_categories",
        "selected_namespace",
        "missing_facts",
        "asked_missing_facts",
        "asked_missing_fact_keys",
        "next_question",
        "intent",
        "selected_tool",
        "matched_rule_id",
        "verification_status",
        "unsupported_claims",
        "extracted_facts",
        "error",
        "question",
        "answer",
    ]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for result in results:
            agent_state = result.get("agent_state", {})
            writer.writerow(
                {
                    "case_id": result["case_id"],
                    "mode": result["mode"],
                    "passed": result["passed"],
                    "turn_count": result.get("turn_count", 1),
                    "conversation_id": result.get("conversation_id") or "",
                    "latency_ms": result["latency_ms"],
                    "citation_count": result["citation_count"],
                    "retrieval_count": result["retrieval_count"],
                    "needs_clarification": agent_state.get("needs_clarification"),
                    "selected_categories": "|".join(agent_state.get("selected_categories") or []),
                    "selected_namespace": agent_state.get("selected_namespace") or "",
                    "missing_facts": "|".join(agent_state.get("missing_facts") or []),
                    "asked_missing_facts": "|".join(agent_state.get("asked_missing_facts") or []),
                    "asked_missing_fact_keys": "|".join(agent_state.get("asked_missing_fact_keys") or []),
                    "next_question": agent_state.get("next_question") or "",
                    "intent": agent_state.get("intent") or "",
                    "selected_tool": agent_state.get("selected_tool") or "",
                    "matched_rule_id": agent_state.get("matched_rule_id") or "",
                    "verification_status": agent_state.get("verification_status") or "",
                    "unsupported_claims": "|".join(agent_state.get("unsupported_claims") or []),
                    "extracted_facts": json.dumps(
                        agent_state.get("extracted_facts") or {},
                        ensure_ascii=False,
                    ),
                    "error": result.get("error") or "",
                    "question": result["question"],
                    "answer": result["answer"],
                }
            )


def write_summary_svg(summary: dict[str, Any], path: Path) -> None:
    modes = list(summary["by_mode"].keys())
    metrics = [
        ("pass_rate", "Pass rate", 1.0, "#2f7d62"),
        ("avg_citations", "Avg citations", None, "#4267b2"),
        ("clarification_count", "Clarifications", None, "#b05a2a"),
        ("avg_latency_ms", "Avg latency ms", None, "#6f5a9a"),
    ]
    width = 920
    row_height = 112
    height = 90 + len(metrics) * row_height
    left = 180
    bar_max_width = 560

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="32" y="42" font-family="Arial" font-size="24" font-weight="700" fill="#1f2933">Agentic RAG Evaluation Summary</text>',
        f'<text x="32" y="68" font-family="Arial" font-size="13" fill="#52606d">Generated at {html.escape(summary["generated_at"])}</text>',
    ]

    y = 104
    for key, label, fixed_max, color in metrics:
        values = [float(summary["by_mode"][mode][key]) for mode in modes]
        max_value = fixed_max if fixed_max is not None else max(values + [1.0])
        lines.append(
            f'<text x="32" y="{y}" font-family="Arial" font-size="16" font-weight="700" fill="#1f2933">{html.escape(label)}</text>'
        )
        y += 26
        for mode, value in zip(modes, values):
            bar_width = 0 if max_value == 0 else int((value / max_value) * bar_max_width)
            display_value = f"{value:.2f}" if key != "clarification_count" else str(int(value))
            lines.extend(
                [
                    f'<text x="52" y="{y + 16}" font-family="Arial" font-size="13" fill="#323f4b">{html.escape(mode)}</text>',
                    f'<rect x="{left}" y="{y}" width="{bar_max_width}" height="22" fill="#edf2f7"/>',
                    f'<rect x="{left}" y="{y}" width="{bar_width}" height="22" fill="{color}"/>',
                    f'<text x="{left + bar_max_width + 16}" y="{y + 16}" font-family="Arial" font-size="13" fill="#323f4b">{display_value}</text>',
                ]
            )
            y += 32
        y += 26

    lines.append("</svg>")
    path.write_text("\n".join(lines), encoding="utf-8")


def shorten(value: str, max_length: int = 240) -> str:
    normalized = " ".join(value.split())
    if len(normalized) <= max_length:
        return normalized
    return normalized[: max_length - 3] + "..."


async def async_main() -> None:
    args = parse_args()
    modes = [mode.strip() for mode in args.modes.split(",") if mode.strip()]
    cases = load_cases(args.cases, limit=args.limit)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = args.output_dir / timestamp

    print(f"Loaded {len(cases)} cases from {args.cases}")
    print(f"Running modes: {', '.join(modes)}")
    print("Calling Python services directly; no HTTP API is used.")

    results = await run_eval(
        cases=cases,
        modes=modes,
        top_k=args.top_k,
        knowledge_base_id=args.knowledge_base_id,
        rag_category_mode=args.rag_category_mode,
    )
    summary = summarize(results)
    write_outputs(results, summary, output_dir)

    print("\nSummary")
    for mode, mode_summary in summary["by_mode"].items():
        print(
            f"- {mode}: pass_rate={mode_summary['pass_rate']}, "
            f"passed={mode_summary['passed']}/{mode_summary['cases']}, "
            f"avg_latency_ms={mode_summary['avg_latency_ms']}, "
            f"avg_citations={mode_summary['avg_citations']}, "
            f"clarifications={mode_summary['clarification_count']}, "
            f"category_accuracy={format_metric(mode_summary['category_accuracy'])}, "
            f"tool_accuracy={format_metric(mode_summary['tool_selection_accuracy'])}, "
            f"wrong_fee_rate={mode_summary['wrong_fee_rate']}"
        )
    print(f"\nWrote evaluation outputs to: {output_dir}")


def main() -> None:
    asyncio.run(async_main())


def format_metric(metric: dict[str, Any]) -> str:
    value = metric.get("accuracy")
    return "n/a" if value is None else str(value)


if __name__ == "__main__":
    main()
