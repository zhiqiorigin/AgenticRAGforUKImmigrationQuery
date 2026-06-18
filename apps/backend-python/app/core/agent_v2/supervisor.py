from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.agent_v2.agents.critic import CriticAgent
from app.core.agent_v2.agents.evidence_answer import EvidenceAnswerAgent, NO_EVIDENCE_ANSWER
from app.core.agent_v2.agents.query_retrieval import QueryRetrievalAgent
from app.core.agent_v2.contracts import CriticDecision, DraftAnswer, EvidencePack, RetrievalBundle
from app.domain.immigration.categories import missing_fact_key_for_question, topic_name_for_slug
from app.schemas.chat import AgentState, RAGQueryResponse


class AgentV2Supervisor:
    """Deterministic state machine for the compact 3-agent flow."""

    def __init__(
        self,
        *,
        query_retrieval_agent: QueryRetrievalAgent | None = None,
        evidence_answer_agent: EvidenceAnswerAgent | None = None,
        critic_agent: CriticAgent | None = None,
    ):
        self.query_retrieval_agent = query_retrieval_agent or QueryRetrievalAgent()
        self.evidence_answer_agent = evidence_answer_agent or EvidenceAnswerAgent()
        self.critic_agent = critic_agent or CriticAgent()

    async def run(
        self,
        *,
        db: Session,
        question: str,
        top_k: int,
        knowledge_base_id: str | None,
        category: str | None = None,
        known_facts: dict | None = None,
        prior_intent: str | None = None,
        asked_missing_facts: list[str] | None = None,
        asked_missing_fact_keys: list[str] | None = None,
        system_prompt: str | None = None,
    ) -> RAGQueryResponse:
        retry_count = 0
        revision_count = 0
        bundle = await self.query_retrieval_agent.run(
            db=db,
            question=question,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=category,
            known_facts=known_facts,
            prior_intent=prior_intent,
            retry=False,
        )
        evidence_pack, draft = await self.evidence_answer_agent.run(
            question=question,
            bundle=bundle,
            system_prompt=system_prompt,
        )
        decision = self.critic_agent.run(
            bundle=bundle,
            evidence_pack=evidence_pack,
            draft=draft,
            retry_count=retry_count,
            revision_count=revision_count,
        )

        if decision.verdict == "retry_retrieval":
            retry_count = 1
            bundle = await self.query_retrieval_agent.run(
                db=db,
                question=question,
                top_k=top_k,
                knowledge_base_id=knowledge_base_id,
                category=category,
                known_facts=known_facts,
                prior_intent=prior_intent,
                retry=True,
            )
            evidence_pack, draft = await self.evidence_answer_agent.run(
                question=question,
                bundle=bundle,
                system_prompt=system_prompt,
            )
            decision = self.critic_agent.run(
                bundle=bundle,
                evidence_pack=evidence_pack,
                draft=draft,
                retry_count=retry_count,
                revision_count=revision_count,
            )

        if decision.verdict == "revise_once":
            revision_count = 1
            # Keep revision bounded and evidence-only. A second LLM rewrite is
            # deliberately routed through the Evidence & Answer agent with the
            # same accepted evidence, not a new search pass.
            evidence_pack, draft = await self.evidence_answer_agent.run(
                question=question,
                bundle=bundle,
                system_prompt=system_prompt,
            )
            decision = self.critic_agent.run(
                bundle=bundle,
                evidence_pack=evidence_pack,
                draft=draft,
                retry_count=retry_count,
                revision_count=revision_count,
            )

        if decision.verdict == "refuse_no_evidence":
            draft = DraftAnswer(answer_type="no_evidence", answer=NO_EVIDENCE_ANSWER)

        return self._response(
            question=question,
            bundle=bundle,
            evidence_pack=evidence_pack,
            draft=draft,
            decision=decision,
            retry_count=retry_count,
            revision_count=revision_count,
            asked_missing_facts=asked_missing_facts or [],
            asked_missing_fact_keys=asked_missing_fact_keys or [],
        )

    def _response(
        self,
        *,
        question: str,
        bundle: RetrievalBundle,
        evidence_pack: EvidencePack,
        draft: DraftAnswer,
        decision: CriticDecision,
        retry_count: int,
        revision_count: int,
        asked_missing_facts: list[str],
        asked_missing_fact_keys: list[str],
    ) -> RAGQueryResponse:
        selected_tool = self._selected_tool(bundle=bundle, draft=draft)
        citations = evidence_pack.accepted_citations
        if draft.answer_type in {"clarification", "no_evidence"} and decision.verdict != "approve":
            citations = [] if draft.answer_type == "clarification" else citations
        next_question = bundle.query_plan.missing_facts[0] if bundle.query_plan.missing_facts else None
        updated_asked_missing_facts = list(asked_missing_facts)
        updated_asked_missing_fact_keys = list(asked_missing_fact_keys)
        if draft.answer_type == "clarification" and next_question and next_question not in updated_asked_missing_facts:
            updated_asked_missing_facts.append(next_question)
            fact_key = missing_fact_key_for_question(bundle.query_plan.category, next_question)
            if fact_key and fact_key not in updated_asked_missing_fact_keys:
                updated_asked_missing_fact_keys.append(fact_key)

        return RAGQueryResponse(
            question=question,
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
                asked_missing_facts=updated_asked_missing_facts,
                asked_missing_fact_keys=updated_asked_missing_fact_keys,
                next_question=next_question,
                verification_status="approved" if decision.verdict == "approve" else decision.verdict,
                verification_checks=[key for key, value in decision.checks.items() if value],
                unsupported_claims=decision.unsupported_claims,
                reflection_verdict=decision.verdict,
                reflection_checks=decision.checks,
                revision_instructions=decision.revision_instruction,
                reflection_attempt_count=1 + revision_count,
                evidence_sufficiency=evidence_pack.evidence_sufficiency,
                next_action=self._next_action(decision.verdict),
                query_plan=self._query_plan_trace(bundle),
                retrieval_plan=self._retrieval_plan_trace(bundle),
                tool_calls=[tool_call.__dict__ for tool_call in bundle.tool_calls],
                evidence_pack_summary=self._evidence_pack_trace(evidence_pack),
                critic_verdict=decision.verdict,
                failure_stage=self._failure_stage(decision),
                retry_count=retry_count,
                revision_count=revision_count,
            ),
        )

    def _selected_tool(self, *, bundle: RetrievalBundle, draft: DraftAnswer) -> str:
        if draft.answer_type == "clarification":
            return "clarification"
        if draft.answer_type == "rule_answer":
            return "fee_rule"
        return "vector_retrieval"

    def _next_action(self, verdict: str) -> str:
        if verdict == "approve":
            return "return"
        if verdict == "clarify":
            return "ask_clarification"
        if verdict == "retry_retrieval":
            return "retry_retrieval"
        if verdict == "revise_once":
            return "revise"
        return "refuse_no_evidence"

    def _failure_stage(self, decision: CriticDecision) -> str:
        if decision.verdict == "approve":
            return "none"
        if decision.verdict == "retry_retrieval":
            return "retrieval"
        if decision.verdict == "revise_once":
            return "generation"
        if decision.verdict == "clarify":
            return "agent"
        return "reflection"

    def _query_plan_trace(self, bundle: RetrievalBundle) -> dict:
        return {
            "category": bundle.query_plan.category,
            "intent": bundle.query_plan.intent,
            "route_namespace": bundle.query_plan.route_namespace,
            "facts": bundle.query_plan.facts,
            "missing_facts": bundle.query_plan.missing_facts,
            "requires_clarification": bundle.query_plan.requires_clarification,
            "risk_level": bundle.query_plan.risk_level,
            "avoid_topics": bundle.query_plan.avoid_topics,
        }

    def _retrieval_plan_trace(self, bundle: RetrievalBundle) -> dict:
        return {
            "primary_namespace": bundle.retrieval_plan.primary_namespace,
            "alternate_namespaces": bundle.retrieval_plan.alternate_namespaces,
            "semantic_queries": bundle.retrieval_plan.semantic_queries,
            "lexical_queries": bundle.retrieval_plan.lexical_queries,
            "fallback_used": bundle.retrieval_plan.fallback_used,
        }

    def _evidence_pack_trace(self, evidence_pack: EvidencePack) -> dict:
        return {
            "accepted_count": len(evidence_pack.accepted_citations),
            "rejected_count": len(evidence_pack.rejected_citations),
            "matched_rule_id": evidence_pack.matched_rule.rule_id if evidence_pack.matched_rule else None,
            "topic_match": evidence_pack.topic_match,
            "evidence_sufficiency": evidence_pack.evidence_sufficiency,
            "missing_evidence": evidence_pack.missing_evidence,
        }

