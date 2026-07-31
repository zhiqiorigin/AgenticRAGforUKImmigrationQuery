from app.core.agent_v2.prompts import NO_EVIDENCE_ANSWER
from app.core.agent_v2.contracts import AgentIORecord, DraftAnswer
from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.policies.final_answer_self_check import FinalAnswerSelfCheckPolicy
from app.core.agent_v2.policies.constrained_output import ConstrainedOutputPolicy
from app.core.agent_v2.policies.markdown_output import MarkdownOutputPolicy
from app.domain.immigration.categories import missing_fact_key_for_question, topic_name_for_slug
from app.schemas.chat import AgentState, RAGQueryResponse
from app.core.agent_v2.runtime.events import trace_public_stage


class FinalResponseNode:
    def __init__(
        self,
        *,
        answer_self_check: FinalAnswerSelfCheckPolicy | None = None,
        constrained_output: ConstrainedOutputPolicy | None = None,
        markdown_output: MarkdownOutputPolicy | None = None,
    ):
        self.answer_self_check = answer_self_check or FinalAnswerSelfCheckPolicy()
        self.constrained_output = constrained_output or ConstrainedOutputPolicy()
        self.markdown_output = markdown_output or MarkdownOutputPolicy()

    @trace_public_stage("final_response")
    def __call__(self, state: AgentV2GraphState) -> dict:
        bundle = state["bundle"]
        evidence_pack = state["evidence_pack"]
        decision = state["decision"]
        draft = state["draft"]
        gate_verdict = state.get("gate_decision").verdict if state.get("gate_decision") else "accept"
        reflection_ran = gate_verdict == "accept"
        diagnostic_verdict = decision.verdict if reflection_ran else gate_verdict
        if decision.verdict == "refuse" and draft.answer_type != "refusal":
            draft = DraftAnswer(answer_type="no_evidence", answer=NO_EVIDENCE_ANSWER)
        draft, removed_claims = self.answer_self_check.apply(draft=draft, decision=decision)
        draft, markdown_output_applied = self.markdown_output.apply(draft)
        draft, constrained_output_applied = self.constrained_output.apply(
            draft=draft,
            question=state["question"],
            system_prompt=state.get("system_prompt"),
        )

        selected_tool = self._selected_tool(bundle=bundle, draft=draft)
        citations = evidence_pack.accepted_citations
        if draft.answer_type in {"clarification", "refusal"} and decision.verdict != "approve":
            citations = []
        next_question = bundle.query_plan.missing_facts[0] if bundle.query_plan.missing_facts else None
        asked_facts = list(state.get("asked_missing_facts", []))
        asked_keys = list(state.get("asked_missing_fact_keys", []))
        if draft.answer_type == "clarification" and next_question and next_question not in asked_facts:
            asked_facts.append(next_question)
            fact_key = missing_fact_key_for_question(bundle.query_plan.category, next_question)
            if fact_key and fact_key not in asked_keys:
                asked_keys.append(fact_key)
        agent_io_trace = [
            record.to_trace() if hasattr(record, "to_trace") else dict(record)
            for record in state.get("agent_io", [])
        ]
        if removed_claims:
            agent_io_trace.append(
                AgentIORecord(
                    agent="system_guard",
                    input={
                        "phase": "final_answer_self_check",
                        "critic_verdict": decision.verdict,
                    },
                    output={
                        "action": "removed_unsupported_claims",
                        "removed_claims": removed_claims,
                    },
                    tool_requests=[],
                ).to_trace()
            )
        if constrained_output_applied:
            agent_io_trace.append(
                AgentIORecord(
                    agent="system_guard",
                    input={"phase": "constrained_output_contract"},
                    output={
                        "action": "formatted_grounded_answer",
                        "answer": draft.answer,
                    },
                    tool_requests=[],
                ).to_trace()
            )
        if markdown_output_applied:
            agent_io_trace.append(
                AgentIORecord(
                    agent="system_guard",
                    input={"phase": "markdown_output_contract"},
                    output={
                        "action": "normalized_markdown_layout",
                        "answer": draft.answer,
                    },
                    tool_requests=[],
                ).to_trace()
            )
        unsupported_claims = list(dict.fromkeys([*decision.unsupported_claims, *removed_claims]))
        revision_instruction = decision.revision_instruction
        if removed_claims:
            suffix = " Final answer self-check removed unsupported or overgeneralized claims before returning."
            revision_instruction = f"{revision_instruction or ''}{suffix}".strip()

        response = RAGQueryResponse(
            question=state["question"],
            answer=draft.answer,
            citations=citations,
            retrieval_count=len(citations),
            agent_state=AgentState(
                mode="agentic_v2",
                needs_clarification=draft.answer_type == "clarification",
                intent=bundle.query_plan.intent,
                selected_categories=[bundle.query_plan.category] if bundle.query_plan.category else [],
                alternate_categories=bundle.query_plan.alternate_categories,
                selected_topic_slug=bundle.query_plan.category,
                selected_topic_name=topic_name_for_slug(bundle.query_plan.category),
                selected_topics=[bundle.query_plan.category] if bundle.query_plan.category else [],
                selected_namespace=bundle.retrieval_plan.primary_namespace,
                alternate_namespaces=bundle.retrieval_plan.alternate_namespaces,
                selected_tool=selected_tool,
                matched_rule_id=bundle.rule_evidence.rule_id if bundle.rule_evidence else None,
                extracted_facts=bundle.query_plan.facts,
                missing_facts=bundle.query_plan.missing_facts,
                asked_missing_facts=asked_facts,
                asked_missing_fact_keys=asked_keys,
                next_question=next_question,
                verification_status="approved" if diagnostic_verdict == "approve" else diagnostic_verdict,
                verification_checks=[key for key, value in decision.checks.items() if value],
                unsupported_claims=unsupported_claims,
                reflection_verdict=decision.verdict if reflection_ran else None,
                reflection_checks=decision.checks,
                revision_instructions=revision_instruction,
                reflection_attempt_count=(
                    (1 + state.get("answer_revision_count", 0))
                    if state.get("semantic_reflection_run", False)
                    else 0
                ),
                evidence_sufficiency=evidence_pack.evidence_sufficiency,
                next_action=(
                    "ask_clarification"
                    if draft.answer_type == "clarification"
                    else state["scope_decision"].next_action
                    if draft.answer_type == "refusal" and state.get("scope_decision")
                    else self._next_action(decision.verdict)
                ),
                query_plan=self._query_plan_trace(
                    bundle,
                    state.get("scope_decision"),
                    state=state,
                ),
                retrieval_plan=self._retrieval_plan_trace(bundle),
                tool_calls=self._tool_call_traces(state),
                retrieval_trace=self._retrieval_trace(state, evidence_pack),
                evidence_pack_summary=self._evidence_pack_trace(evidence_pack),
                critic_verdict=decision.verdict if reflection_ran else "not_run",
                evidence_gate_verdict=gate_verdict,
                retrieval_passes=self._retrieval_pass_traces(state),
                termination_reason=self._termination_reason(
                    draft_type=draft.answer_type,
                    gate_verdict=gate_verdict,
                    reflection_verdict=decision.verdict if reflection_ran else None,
                    scope_decision=state.get("scope_decision"),
                ),
                failure_stage=(
                    "retrieval"
                    if gate_verdict == "no_evidence"
                    else "safety"
                    if gate_verdict == "refuse" and state.get("scope_decision") and state["scope_decision"].scope == "unsafe_request"
                    else "scope"
                    if gate_verdict == "refuse"
                    else "agent"
                    if gate_verdict == "clarify"
                    else self._failure_stage(decision.verdict)
                ),
                retry_count=state.get("retrieval_retry_count", 0),
                revision_count=state.get("answer_revision_count", 0),
                agent_io_trace=agent_io_trace,
            ),
        )
        return {"draft": draft, "response": response}

    def _termination_reason(
        self,
        *,
        draft_type: str,
        gate_verdict: str,
        reflection_verdict: str | None,
        scope_decision=None,
    ) -> str:
        if gate_verdict == "refuse" and scope_decision is not None:
            return f"scope:{scope_decision.scope}"
        if gate_verdict != "accept":
            return f"evidence_gate:{gate_verdict}"
        if draft_type == "no_evidence":
            return "reflection:unsupported"
        return f"reflection:{reflection_verdict or 'not_run'}"

    def _retrieval_pass_traces(self, state: AgentV2GraphState) -> list[dict]:
        return [
            {
                "pass_id": item.pass_id,
                "query": item.query,
                "route": item.route,
                "section_targets": item.section_targets,
                "candidate_count": len(item.candidates),
                "citation_count": len(item.citations),
                "started_reason": item.started_reason,
                "failure_reason": item.failure_reason,
            }
            for item in state.get("retrieval_passes", [])
        ]

    def _selected_tool(self, *, bundle, draft: DraftAnswer) -> str:
        if draft.answer_type == "clarification":
            return "clarification"
        if draft.answer_type == "refusal":
            return "scope_policy"
        if draft.answer_type == "rule_answer":
            return "fee_rule"
        return "hybrid_retrieval"

    def _next_action(self, verdict: str) -> str:
        return {
            "approve": "return",
            "partial": "return_partial",
            "revise": "revise",
        }.get(verdict, "refuse")

    def _failure_stage(self, verdict: str) -> str:
        return {
            "approve": "none",
            "partial": "completeness",
            "revise": "generation",
        }.get(verdict, "reflection")

    def _query_plan_trace(self, bundle, scope=None, *, state: AgentV2GraphState | None = None) -> dict:
        plan = bundle.query_plan
        retrieval_reflection = (
            state.get("retrieval_reflection_decision") if state is not None else None
        )
        return {
            "category": plan.category,
            "intent": plan.intent,
            "route": plan.route,
            "route_id": plan.route_id,
            "route_namespace": plan.route_namespace,
            "facts": plan.facts,
            "missing_facts": plan.missing_facts,
            "requires_clarification": plan.requires_clarification,
            "risk_level": plan.risk_level,
            "avoid_topics": plan.avoid_topics,
            "required_facts": plan.required_facts,
            "answer_points": [
                {
                    "id": point.id,
                    "kind": point.kind,
                    "text": point.text,
                    "requires_user_fact": point.requires_user_fact,
                }
                for point in plan.answer_points
            ],
            "mentioned_entities": plan.mentioned_entities,
            "intent_summary": plan.intent_summary,
            "retrieval_targets": [
                {
                    "query": target.query,
                    "namespace": target.namespace,
                    "route_id": target.route_id,
                    "purpose": target.purpose,
                    "required": target.required,
                }
                for target in plan.retrieval_targets
            ],
            "route_confidence": plan.route_confidence,
            "decision_source": plan.decision_source,
            "route_history": list(state.get("route_history", [])) if state is not None else [],
            "route_retry_count": state.get("route_retry_count", 0) if state is not None else 0,
            "diagnostic_retry_count": (
                state.get("diagnostic_retry_count", 0) if state is not None else 0
            ),
            "retrieval_reflection": (
                retrieval_reflection.model_dump() if retrieval_reflection is not None else None
            ),
            "scope_decision": (
                {
                    "scope": scope.scope,
                    "next_action": scope.next_action,
                    "reason_code": scope.reason_code,
                    "route_id": scope.route_id,
                    "intent": scope.intent,
                    "required_facts": scope.required_facts,
                }
                if scope is not None
                else None
            ),
        }

    def _retrieval_plan_trace(self, bundle) -> dict:
        plan = bundle.retrieval_plan
        return {
            "primary_namespace": plan.primary_namespace,
            "route_id": plan.route_id,
            "alternate_namespaces": plan.alternate_namespaces,
            "semantic_queries": plan.semantic_queries,
            "lexical_queries": plan.lexical_queries,
            "targets": [
                {
                    "query": target.query,
                    "namespace": target.namespace,
                    "route_id": target.route_id,
                    "purpose": target.purpose,
                    "required": target.required,
                }
                for target in plan.targets
            ],
            "fallback_used": plan.fallback_used,
            "allow_global_fallback": plan.allow_global_fallback,
            "fallback_reason": plan.fallback_reason,
        }

    def _evidence_pack_trace(self, evidence_pack) -> dict:
        return {
            "accepted_count": len(evidence_pack.accepted_citations),
            "rejected_count": len(evidence_pack.rejected_citations),
            "selected_citation_ids": evidence_pack.selected_citation_ids,
            "guarded_candidate_count": len(evidence_pack.guarded_candidate_ids),
            "evidence_guard_ran": evidence_pack.evidence_guard_ran,
            "matched_rule_id": evidence_pack.matched_rule.rule_id if evidence_pack.matched_rule else None,
            "topic_match": evidence_pack.topic_match,
            "evidence_sufficiency": evidence_pack.evidence_sufficiency,
            "missing_evidence": evidence_pack.missing_evidence,
            "coverage_by_answer_point": evidence_pack.coverage_by_answer_point,
            "uncovered_answer_points": evidence_pack.uncovered_answer_points,
            "evidence_status_by_citation": evidence_pack.evidence_status_by_citation,
            "active_pass_id": getattr(evidence_pack, "active_pass_id", None),
            "failure_reason": evidence_pack.failure_reason,
        }

    def _tool_call_traces(self, state: AgentV2GraphState) -> list[dict]:
        calls = []
        for result in state.get("tool_results", []):
            trace = result.trace
            calls.append(
                {
                    "tool_call_id": result.tool_call_id,
                    "pass_id": result.pass_id,
                    "tool": trace.tool if trace else None,
                    "query": trace.query if trace else None,
                    "namespace": trace.namespace if trace else None,
                    "result_count": trace.result_count if trace else len(result.candidates),
                    "metadata": trace.metadata if trace else {},
                    "rule_id": result.rule_evidence.rule_id if result.rule_evidence else None,
                }
            )
        return calls

    def _retrieval_trace(self, state: AgentV2GraphState, evidence_pack) -> list[dict]:
        accepted_ids = {citation.source_id for citation in evidence_pack.accepted_citations}
        rejected_ids = {citation.source_id for citation in evidence_pack.rejected_citations}
        selected_ids = set(evidence_pack.selected_citation_ids)
        guarded_ids = set(evidence_pack.guarded_candidate_ids)
        evidence_guard_ran = evidence_pack.evidence_guard_ran
        retrievals = []
        for result in state.get("tool_results", []):
            if not result.candidates:
                continue
            trace = result.trace
            # Preserve the complete retrieval boundary. Downstream evaluation
            # must distinguish candidate recall from evidence selection and
            # final acceptance instead of treating accepted citations as the
            # only items that retrieval returned.
            evidence_candidates = list(result.candidates)
            retrievals.append(
                {
                    "tool_call_id": result.tool_call_id,
                    "pass_id": result.pass_id,
                    "tool": trace.tool if trace else None,
                    "query": trace.query if trace else None,
                    "namespace": trace.namespace if trace else None,
                    "result_count": len(evidence_candidates),
                    "raw_result_count": len(result.candidates),
                    "candidates": [
                        {
                            "chunk_id": candidate.chunk_id,
                            "document_id": candidate.document_id,
                            "title": candidate.title,
                            "url": candidate.url,
                            "category": candidate.category,
                            "topic_name": candidate.topic_name,
                            "topic_slug": candidate.topic_slug,
                            "section_path": candidate.section_path,
                            "section_title": candidate.section_title,
                            "content": candidate.content,
                            "score": candidate.score,
                            "vector_rank": candidate.vector_rank,
                            "bm25_rank": candidate.bm25_rank,
                            "bm25_score": candidate.bm25_score,
                            "evidence_status": self._candidate_evidence_status(
                                candidate_id=candidate.chunk_id,
                                accepted_ids=accepted_ids,
                                rejected_ids=rejected_ids,
                                selected_ids=selected_ids,
                                guarded_ids=guarded_ids,
                                evidence_guard_ran=evidence_guard_ran,
                            ),
                            "selected_for_evidence_review": candidate.chunk_id in selected_ids,
                            "evidence_rejection_reason": self._candidate_rejection_reason(
                                candidate_id=candidate.chunk_id,
                                accepted_ids=accepted_ids,
                                rejected_ids=rejected_ids,
                                selected_ids=selected_ids,
                                guarded_ids=guarded_ids,
                                evidence_guard_ran=evidence_guard_ran,
                            ),
                        }
                        for candidate in evidence_candidates
                    ],
                }
            )
        return retrievals

    def _candidate_evidence_status(
        self,
        *,
        candidate_id: str,
        accepted_ids: set[str],
        rejected_ids: set[str],
        selected_ids: set[str],
        guarded_ids: set[str],
        evidence_guard_ran: bool,
    ) -> str:
        if candidate_id in accepted_ids:
            return "accepted"
        if evidence_guard_ran and candidate_id not in guarded_ids:
            return "rejected"
        if candidate_id in rejected_ids:
            return "selected_unsupported"
        if candidate_id in selected_ids:
            return "selected_unsupported"
        return "unselected"

    def _candidate_rejection_reason(
        self,
        *,
        candidate_id: str,
        accepted_ids: set[str],
        rejected_ids: set[str],
        selected_ids: set[str],
        guarded_ids: set[str],
        evidence_guard_ran: bool,
    ) -> str | None:
        if candidate_id in accepted_ids:
            return None
        if evidence_guard_ran and candidate_id not in guarded_ids:
            return "evidence_guard_rejected"
        if candidate_id in rejected_ids or candidate_id in selected_ids:
            return "selected_but_not_supported_by_answer_points"
        return "not_selected_for_answer"
