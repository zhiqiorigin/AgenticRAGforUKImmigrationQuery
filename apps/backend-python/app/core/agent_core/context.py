from __future__ import annotations

import hashlib
import json
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.core.agent_core.contracts import (
    AgentRunRequest,
    EvidenceLedger,
    GenerationCursorV1,
    WorkingStateV1,
    QuestionFrame,
)


class ConversationTurn(BaseModel):
    user: str
    assistant: str


class ConversationContext(BaseModel):
    recent_turns: list[ConversationTurn] = Field(default_factory=list)
    rolling_summary: str | None = None
    confirmed_facts: dict[str, Any] = Field(default_factory=dict)


class ContextBudget(BaseModel):
    max_input_chars: int = Field(default=24000, ge=4000)
    history_chars: int = Field(default=5000, ge=0)
    evidence_chars: int = Field(default=12000, ge=1000)
    observation_chars: int = Field(default=4000, ge=500)


class ContextEnvelopeV1(BaseModel):
    schema_version: Literal["context-envelope.v1"] = "context-envelope.v1"
    run_id: str
    request: AgentRunRequest
    conversation: ConversationContext
    working_state: WorkingStateV1
    evidence: EvidenceLedger
    cursor: GenerationCursorV1
    budget: ContextBudget
    active_skill_ids: list[str] = Field(default_factory=list)
    compaction: dict[str, Any] = Field(default_factory=dict)
    context_hash: str = ""


class ContextBuilder:
    """Builds deterministic, phase-minimal context projections."""

    def build(
        self,
        *,
        request: AgentRunRequest,
        conversation: ConversationContext | None = None,
        budget: ContextBudget | None = None,
    ) -> ContextEnvelopeV1:
        envelope = ContextEnvelopeV1(
            run_id=request.run_id,
            request=request,
            conversation=conversation
            or ConversationContext(confirmed_facts=request.known_facts),
            working_state=WorkingStateV1(
                goal=request.question,
                question_frame=QuestionFrame.from_request(request),
            ),
            evidence=EvidenceLedger(),
            cursor=GenerationCursorV1(),
            budget=budget or ContextBudget(),
        )
        self._compact_conversation(envelope)
        envelope.context_hash = self.hash(envelope)
        return envelope

    def project(
        self,
        envelope: ContextEnvelopeV1,
        *,
        phase: Literal["router", "react", "answer", "verifier"],
    ) -> dict[str, Any]:
        base = {
            "schema_version": envelope.schema_version,
            "run_id": envelope.run_id,
            "current_request": envelope.request.question,
            "confirmed_facts": envelope.conversation.confirmed_facts,
            "recent_turns": [
                turn.model_dump(mode="json")
                for turn in envelope.conversation.recent_turns[-4:]
            ],
        }
        if phase == "router":
            return {
                **base,
                "conversation_summary": envelope.conversation.rolling_summary,
                "prior_intent": envelope.request.prior_intent,
                "category": envelope.request.category,
            }
        if phase == "react":
            return {
                **base,
                "goal": envelope.working_state.goal,
                "iteration": envelope.working_state.iteration,
                "evidence_gaps": envelope.working_state.evidence_gaps,
                "observations": envelope.working_state.observation_summaries[
                    -4:
                ],
                "search_queries": envelope.evidence.search_queries,
                "generation_cursor": envelope.cursor.model_dump(mode="json"),
            }
        evidence = [
            item.model_dump(mode="json")
            for item in self._bounded_evidence(envelope)
        ]
        if phase == "answer":
            return {
                **base,
                "accepted_evidence": evidence,
                "generation_cursor": envelope.cursor.model_dump(mode="json"),
                "expression_preferences": envelope.request.additional_instructions,
            }
        return {
            "current_request": envelope.request.question,
            "accepted_evidence": evidence,
            "evidence_gaps": envelope.evidence.gaps,
        }

    def refresh_hash(self, envelope: ContextEnvelopeV1) -> None:
        envelope.context_hash = self.hash(envelope)

    def hash(self, envelope: ContextEnvelopeV1) -> str:
        payload = envelope.model_dump(mode="json", exclude={"context_hash"})
        canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def _bounded_evidence(self, envelope: ContextEnvelopeV1):
        remaining = envelope.budget.evidence_chars
        selected = []
        for item in envelope.evidence.accepted:
            size = len(item.content)
            if selected and size > remaining:
                break
            selected.append(item)
            remaining -= size
            if remaining <= 0:
                break
        return selected

    def _compact_conversation(self, envelope: ContextEnvelopeV1) -> None:
        turns = envelope.conversation.recent_turns
        before_chars = sum(len(turn.user) + len(turn.assistant) for turn in turns)
        remaining = envelope.budget.history_chars
        retained_reversed: list[ConversationTurn] = []
        for turn in reversed(turns):
            size = len(turn.user) + len(turn.assistant)
            if retained_reversed and size > remaining:
                break
            retained_reversed.append(turn)
            remaining -= size
            if remaining <= 0:
                break
        retained = list(reversed(retained_reversed))
        envelope.conversation.recent_turns = retained
        if len(retained) != len(turns):
            removed = turns[: len(turns) - len(retained)]
            if removed and not envelope.conversation.rolling_summary:
                summary_parts = []
                for turn in removed[-3:]:
                    summary_parts.append(
                        f"User asked: {turn.user[:160]} Assistant answered: {turn.assistant[:240]}"
                    )
                envelope.conversation.rolling_summary = " ".join(summary_parts)[:1200]
            envelope.compaction = {
                "schema_version": "context-compaction.v1",
                "removed_categories": ["old_conversation_turn_pairs"],
                "history_chars_before": before_chars,
                "history_chars_after": sum(
                    len(turn.user) + len(turn.assistant) for turn in retained
                ),
                "removed_turn_pairs": len(turns) - len(retained),
            }
