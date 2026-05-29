"""Tool execution for clarification, deterministic rules, and vector RAG."""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.agent.components.router import AgentRoute
from app.core.agent.response_builder import AgentResponseBuilder
from app.core.agent.tools.tool_selector import FEE_RULE_TOOL, VECTOR_RETRIEVAL_TOOL
from app.core.rules.fee_rule_service import FeeRuleService
from app.core.verification.citation_verifier import CitationVerifier
from app.domain.immigration.categories import missing_fact_key_for_question
from app.schemas.chat import RAGQueryResponse


@dataclass(frozen=True)
class ToolExecution:
    response: RAGQueryResponse
    selected_tool: str
    matched_rule_id: str | None = None
    allow_revise: bool = False
    missing_evidence: list[str] | None = None


class AgentToolExecutor:
    """Executes the selected policy-evidence tool and builds the draft response."""

    def __init__(
        self,
        *,
        fee_rule_service: FeeRuleService | None = None,
        citation_verifier: CitationVerifier | None = None,
        response_builder: AgentResponseBuilder | None = None,
        rag_service=None,
    ):
        self.fee_rule_service = fee_rule_service or FeeRuleService()
        self.citation_verifier = citation_verifier or CitationVerifier()
        self.response_builder = response_builder or AgentResponseBuilder()
        self.rag_service = rag_service

    def execute_clarification(
        self,
        *,
        question: str,
        route: AgentRoute,
        selected_tool: str,
        asked_missing_facts: list[str],
        asked_missing_fact_keys: list[str],
    ) -> ToolExecution:
        # Clarification is a terminal tool for this turn: no retrieval and no
        # LLM answer. We record which fact question was asked so the next turn
        # can avoid repeating it.
        next_question = self._next_clarification_question(
            missing_facts=route.missing_facts,
            asked_missing_fact_keys=asked_missing_fact_keys,
            category=route.category,
        )
        updated_asked_missing_facts = self._updated_asked_missing_facts(
            asked_missing_facts=asked_missing_facts,
            next_question=next_question,
        )
        updated_asked_missing_fact_keys = self._updated_asked_missing_fact_keys(
            asked_missing_fact_keys=asked_missing_fact_keys,
            next_question=next_question,
            category=route.category,
        )
        answer = self._clarification_answer(next_question)
        verification = self.citation_verifier.verify(
            answer=answer,
            citations=[],
            selected_tool=selected_tool,
        )
        response = self.response_builder.build(
            question=question,
            answer=answer,
            citations=[],
            retrieval_count=0,
            route=route,
            selected_tool=selected_tool,
            needs_clarification=True,
            verification_status=verification.status,
            verification_checks=verification.checks,
            unsupported_claims=verification.unsupported_claims,
            missing_facts=route.missing_facts,
            asked_missing_facts=updated_asked_missing_facts,
            asked_missing_fact_keys=updated_asked_missing_fact_keys,
            next_question=next_question,
        )
        return ToolExecution(
            response=response,
            selected_tool=selected_tool,
            allow_revise=False,
            missing_evidence=[item for item in [next_question] if item],
        )

    def execute_fee_rule(
        self,
        *,
        question: str,
        route: AgentRoute,
        selected_tool: str,
    ) -> ToolExecution | None:
        # Fee rules are deterministic. If the extracted facts do not match a
        # structured rule, return None so the orchestrator can fall back to RAG.
        fee_match = self.fee_rule_service.match(
            category=route.category,
            intent=route.intent,
            facts=route.extracted_facts,
        )
        if not fee_match:
            return None

        verification = self.citation_verifier.verify(
            answer=fee_match.answer,
            citations=[fee_match.citation],
            selected_tool=selected_tool,
            matched_rule_id=fee_match.rule.id,
            expected_amount=fee_match.rule.amount,
        )
        response = self.response_builder.build(
            question=question,
            answer=fee_match.answer,
            citations=[fee_match.citation],
            retrieval_count=1,
            route=route,
            selected_tool=selected_tool,
            needs_clarification=False,
            verification_status=verification.status,
            verification_checks=verification.checks,
            unsupported_claims=verification.unsupported_claims,
            matched_rule_id=fee_match.rule.id,
        )
        return ToolExecution(
            response=response,
            selected_tool=selected_tool,
            matched_rule_id=fee_match.rule.id,
            allow_revise=False,
        )

    async def execute_vector_retrieval(
        self,
        *,
        db: Session,
        question: str,
        top_k: int,
        knowledge_base_id: str | None,
        route: AgentRoute,
        selected_tool: str,
        system_prompt: str | None,
    ) -> ToolExecution:
        # Vector retrieval reuses the standard RAG service. After it returns,
        # annotate the response with the agent route/tool metadata so the API
        # contract remains the same for agentic and non-agentic answers.
        retrieval_question = self._retrieval_question(question=question, route=route)
        response = await self._rag_service().query(
            db=db,
            question=retrieval_question,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=route.category,
            namespace=route.selected_namespace,
            system_prompt=system_prompt,
        )
        response.question = question
        response.citations = self._deduplicate_citations(response.citations)
        response.retrieval_count = len(response.citations)
        response.agent_state.mode = "agentic"
        response.agent_state.intent = route.intent
        response.agent_state.selected_categories = route.selected_categories
        response.agent_state.selected_topic_slug = route.topic_slug
        response.agent_state.selected_topic_name = route.topic_name
        response.agent_state.selected_topics = route.selected_topics
        response.agent_state.selected_namespace = route.selected_namespace
        response.agent_state.selected_tool = (
            VECTOR_RETRIEVAL_TOOL if selected_tool == FEE_RULE_TOOL else selected_tool
        )
        response.agent_state.matched_rule_id = None
        response.agent_state.extracted_facts = route.extracted_facts
        verification = self.citation_verifier.verify(
            answer=response.answer,
            citations=response.citations,
            selected_tool=response.agent_state.selected_tool,
        )
        response.agent_state.verification_status = verification.status
        response.agent_state.verification_checks = verification.checks
        response.agent_state.unsupported_claims = verification.unsupported_claims
        return ToolExecution(
            response=response,
            selected_tool=response.agent_state.selected_tool,
            matched_rule_id=None,
            allow_revise=True,
        )

    def _rag_service(self):
        # Lazy import avoids importing RAG/LLM providers when tests only cover
        # clarification or deterministic rule paths.
        if self.rag_service is None:
            from app.core.rag.service import get_rag_service

            self.rag_service = get_rag_service()
        return self.rag_service

    def _next_clarification_question(
        self,
        missing_facts: list[str],
        asked_missing_fact_keys: list[str],
        category: str | None,
    ) -> str | None:
        for question in missing_facts:
            fact_key = missing_fact_key_for_question(category, question)
            if fact_key not in asked_missing_fact_keys:
                return question
        return missing_facts[0] if missing_facts else None

    def _updated_asked_missing_facts(
        self,
        asked_missing_facts: list[str],
        next_question: str | None,
    ) -> list[str]:
        updated = list(asked_missing_facts)
        if next_question and next_question not in updated:
            updated.append(next_question)
        return updated

    def _updated_asked_missing_fact_keys(
        self,
        asked_missing_fact_keys: list[str],
        next_question: str | None,
        category: str | None,
    ) -> list[str]:
        updated = list(asked_missing_fact_keys)
        fact_key = missing_fact_key_for_question(category, next_question)
        if fact_key and fact_key not in updated:
            updated.append(fact_key)
        return updated

    def _clarification_answer(self, next_question: str | None) -> str:
        if not next_question:
            return "I need a little more information before I can answer this reliably."
        return (
            "I need a little more information before I can answer this reliably. "
            f"{next_question}"
        )

    def _retrieval_question(self, *, question: str, route: AgentRoute) -> str:
        if (
            route.category == "student-visas"
            and route.intent == "eligibility"
            and route.extracted_facts.get("has_cas") is True
        ):
            return "Can I apply for a Student visa if I have a CAS from my university?"
        if (
            route.category == "work-visas"
            and route.intent == "eligibility"
            and route.extracted_facts.get("has_job_offer_or_sponsor") is True
            and route.extracted_facts.get("has_salary") is True
            and route.extracted_facts.get("has_occupation_code") is True
        ):
            return (
                "Am I eligible for a Skilled Worker visa if I have a job offer from a UK licensed sponsor "
                "and I know the salary and occupation code for the role?"
            )
        return question

    def _deduplicate_citations(self, citations):
        deduplicated = []
        seen: set[tuple[str, str | None]] = set()
        for citation in citations:
            key = (citation.url, citation.section_title)
            if key in seen:
                continue
            seen.add(key)
            deduplicated.append(citation)
            if len(deduplicated) >= 3:
                break
        return deduplicated
