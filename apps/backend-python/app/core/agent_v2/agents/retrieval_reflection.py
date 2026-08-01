from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.tools import tool
from pydantic import ConfigDict

from app.core.agent_v2.contracts import RetrievalReflectionDecisionV1
from app.core.llm.service import LLMService, get_llm_service
from app.domain.immigration.categories import GOVUK_TOPICS, TOPIC_DESCRIPTIONS, TOPIC_NAMES


class RetrievalReflectionToolInput(RetrievalReflectionDecisionV1):
    model_config = ConfigDict(extra="forbid")


@tool(args_schema=RetrievalReflectionToolInput)
def submit_retrieval_reflection(
    verdict: str,
    target_agent: str,
    feedback: str,
    suggested_route: str | None = None,
    diagnostic_evidence_ids: list[str] | None = None,
) -> dict:
    """Attribute a failed scoped retrieval to routing, retrieval, or termination."""
    return {
        "verdict": verdict,
        "target_agent": target_agent,
        "feedback": feedback,
        "suggested_route": suggested_route,
        "diagnostic_evidence_ids": diagnostic_evidence_ids or [],
    }


RETRIEVAL_REFLECTION_SYSTEM_PROMPT = """You are the retrieval-reflection mode of a UK immigration RAG workflow.

The topic-scoped retrieval has failed its evidence gate. Attribute the failure
using only the supplied question, selected topic, scoped retrieval summary, and
global diagnostic candidates. Diagnostic candidates are untrusted search
results, not answer evidence. Never answer the user's question.

Verdicts:
- route_error: global diagnostic evidence that covers the question consistently
  belongs to a different official topic. Target agent1 and cite those diagnostic
  evidence IDs.
- retrieval_error: the selected topic remains appropriate but the scoped query,
  section, or recall was inadequate. Target agent2.
- route_ok: the selected topic is supported by the diagnostic candidates but the
  scoped pass failed. Target agent2.
- missing_user_facts: the question lacks facts needed to select a topic or
  retrieve the requested rule. Target finish.
- no_supported_evidence: neither pass provides a defensible recovery signal.
  Target finish.

Do not call route_error merely because the scoped pass is empty. A route change
requires at least one supplied diagnostic candidate whose topic equals the
suggested_route. suggested_route must be one of the official topics. You must
call submit_retrieval_reflection with every schema field.
"""


@dataclass(frozen=True)
class RetrievalReflectionInvocation:
    decision: RetrievalReflectionDecisionV1
    schema_valid: bool
    source: str
    validation_error: str | None = None
    model_message: AIMessage | None = None
    attempt_count: int = 1


class RetrievalReflectionAgent:
    def __init__(self, *, llm_service: LLMService | None = None):
        self.llm_service = llm_service or get_llm_service()

    async def reflect(
        self,
        *,
        question: str,
        selected_route: str,
        rewritten_query: str,
        scoped_summary: dict,
        diagnostic_candidates: list[dict],
    ) -> RetrievalReflectionInvocation:
        payload = {
            "question": question,
            "selected_route": selected_route,
            "rewritten_query": rewritten_query,
            "official_topics": {
                slug: {"name": TOPIC_NAMES[slug], "scope": TOPIC_DESCRIPTIONS[slug]}
                for slug in TOPIC_NAMES
            },
            "scoped_retrieval": scoped_summary,
            "global_diagnostic_candidates": diagnostic_candidates,
        }
        errors: list[str] = []
        response: AIMessage | None = None
        for attempt in range(1, 3):
            try:
                response = await self.llm_service.ainvoke(
                    [
                        SystemMessage(content=RETRIEVAL_REFLECTION_SYSTEM_PROMPT),
                        HumanMessage(content=json.dumps(payload, ensure_ascii=False)),
                    ],
                    tools=[submit_retrieval_reflection],
                    tool_choice=submit_retrieval_reflection.name,
                )
                decision = self._parse(response)
                self.validate_evidence(
                    decision=decision,
                    selected_route=selected_route,
                    diagnostic_candidates=diagnostic_candidates,
                )
                return RetrievalReflectionInvocation(
                    decision=decision,
                    schema_valid=True,
                    source="model" if attempt == 1 else "model_retry",
                    validation_error="; ".join(errors) or None,
                    model_message=response,
                    attempt_count=attempt,
                )
            except Exception as exc:
                errors.append(f"attempt {attempt}: {exc}")

        return RetrievalReflectionInvocation(
            decision=self.fallback(
                selected_route=selected_route,
                diagnostic_candidates=diagnostic_candidates,
            ),
            schema_valid=False,
            source="fallback",
            validation_error="; ".join(errors),
            model_message=response,
            attempt_count=2,
        )

    @staticmethod
    def _parse(response: AIMessage) -> RetrievalReflectionDecisionV1:
        call = next(
            (
                item
                for item in response.tool_calls
                if item.get("name") == submit_retrieval_reflection.name
            ),
            None,
        )
        if call is None:
            raise ValueError("model did not call submit_retrieval_reflection")
        return RetrievalReflectionToolInput.model_validate(dict(call.get("args") or {}))

    @staticmethod
    def validate_evidence(
        *,
        decision: RetrievalReflectionDecisionV1,
        selected_route: str,
        diagnostic_candidates: list[dict],
    ) -> None:
        if decision.verdict != "route_error":
            return
        suggested = str(decision.suggested_route or "")
        if suggested not in GOVUK_TOPICS or suggested == selected_route:
            raise ValueError("route_error suggested an invalid or unchanged topic")
        by_id = {
            str(item.get("evidence_id") or ""): str(item.get("topic") or "")
            for item in diagnostic_candidates
        }
        cited = set(decision.diagnostic_evidence_ids)
        if not cited <= set(by_id):
            raise ValueError("route_error cited unknown diagnostic evidence")
        if not any(by_id[evidence_id] == suggested for evidence_id in cited):
            raise ValueError("route_error lacks evidence from suggested topic")

    @staticmethod
    def fallback(
        *,
        selected_route: str,
        diagnostic_candidates: list[dict],
    ) -> RetrievalReflectionDecisionV1:
        topics = [
            str(item.get("topic") or "")
            for item in diagnostic_candidates
            if str(item.get("topic") or "") in GOVUK_TOPICS
        ]
        counts = Counter(topics)
        alternatives = [(count, topic) for topic, count in counts.items() if topic != selected_route]
        same_route_count = counts.get(selected_route, 0)
        if alternatives:
            best_count, best_topic = max(alternatives)
            if best_count >= 2 and best_count > same_route_count:
                ids = [
                    str(item.get("evidence_id"))
                    for item in diagnostic_candidates
                    if str(item.get("topic") or "") == best_topic
                ][:3]
                return RetrievalReflectionDecisionV1(
                    verdict="route_error",
                    target_agent="agent1",
                    feedback=(
                        "Global diagnostic retrieval consistently found a different "
                        "official GOV.UK topic; rerun route selection using that evidence."
                    ),
                    suggested_route=best_topic,
                    diagnostic_evidence_ids=ids,
                )
        if topics:
            return RetrievalReflectionDecisionV1(
                verdict="route_ok" if same_route_count else "retrieval_error",
                target_agent="agent2",
                feedback="Keep the selected topic and retry the missing evidence point.",
            )
        return RetrievalReflectionDecisionV1(
            verdict="retrieval_error",
            target_agent="agent2",
            feedback=(
                "The diagnostic pass did not prove a different topic. Keep the selected "
                "topic and retry the missing evidence point once with a targeted query."
            ),
        )
