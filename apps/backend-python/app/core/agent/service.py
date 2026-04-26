from sqlalchemy.orm import Session

from app.core.agent.citation_verifier import CitationVerifier
from app.core.agent.conversation_memory import ConversationMemoryService
from app.core.agent.fee_rule_service import FeeRuleService
from app.core.agent.router import AgentRouter
from app.core.agent.tool_selector import CLARIFICATION_TOOL, FEE_RULE_TOOL, VECTOR_RETRIEVAL_TOOL
from app.core.rag.service import get_rag_service
from app.domain.immigration.categories import detect_category, missing_fact_key_for_question
from app.schemas.chat import AgentState, RAGQueryResponse


class AgentService:
    def __init__(self, conversation_memory_service: ConversationMemoryService | None = None):
        self.fee_rule_service = FeeRuleService()
        self.citation_verifier = CitationVerifier()
        self.conversation_memory_service = conversation_memory_service or ConversationMemoryService()
        self.rag_service = get_rag_service()
        self.router = AgentRouter()

    async def query(
        self,
        db: Session,
        question: str,
        top_k: int,
        knowledge_base_id: str | None = None,
        conversation_id: str | None = None,
        category: str | None = None,
        known_facts: dict | None = None,
        prior_intent: str | None = None,
        system_prompt: str | None = None,
    ) -> RAGQueryResponse:
        memory = self.conversation_memory_service.load(db, conversation_id)
        current_category = category or detect_category(question)
        route_category = current_category or memory.category
        use_memory_context = bool(memory.category and route_category == memory.category)
        route_known_facts = {
            **(memory.known_facts if use_memory_context else {}),
            **(known_facts or {}),
        }
        route_prior_intent = prior_intent or (memory.prior_intent if use_memory_context else None)
        asked_missing_facts = memory.asked_missing_facts if use_memory_context else []
        asked_missing_fact_keys = memory.asked_missing_fact_keys if use_memory_context else []

        route = self.router.route(
            question=question,
            category=route_category,
            known_facts=route_known_facts,
            prior_intent=route_prior_intent,
        )

        if route.selected_tool == CLARIFICATION_TOOL:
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
            verification = self.citation_verifier.verify(
                answer="I need a little more information before I can answer this reliably.",
                citations=[],
                selected_tool=route.selected_tool,
            )
            response = RAGQueryResponse(
                question=question,
                answer="I need a little more information before I can answer this reliably.",
                citations=[],
                retrieval_count=0,
                agent_state=AgentState(
                    mode="agentic",
                    needs_clarification=True,
                    intent=route.intent,
                    selected_categories=route.selected_categories,
                    selected_namespace=route.selected_namespace,
                    selected_tool=route.selected_tool,
                    matched_rule_id=None,
                    extracted_facts=route.extracted_facts,
                    missing_facts=route.missing_facts,
                    asked_missing_facts=updated_asked_missing_facts,
                    asked_missing_fact_keys=updated_asked_missing_fact_keys,
                    next_question=next_question,
                    verification_status=verification.status,
                    verification_checks=verification.checks,
                    unsupported_claims=verification.unsupported_claims,
                ),
            )
            self.conversation_memory_service.persist(db, memory, response)
            return response

        if route.selected_tool == FEE_RULE_TOOL:
            fee_match = self.fee_rule_service.match(
                category=route.category,
                intent=route.intent,
                facts=route.extracted_facts,
            )
            if fee_match:
                verification = self.citation_verifier.verify(
                    answer=fee_match.answer,
                    citations=[fee_match.citation],
                    selected_tool=route.selected_tool,
                    matched_rule_id=fee_match.rule.id,
                    expected_amount=fee_match.rule.amount,
                )
                response = RAGQueryResponse(
                    question=question,
                    answer=fee_match.answer,
                    citations=[fee_match.citation],
                    retrieval_count=1,
                    agent_state=AgentState(
                        mode="agentic",
                        needs_clarification=False,
                        intent=route.intent,
                        selected_categories=route.selected_categories,
                        selected_namespace=route.selected_namespace,
                        selected_tool=route.selected_tool,
                        matched_rule_id=fee_match.rule.id,
                        extracted_facts=route.extracted_facts,
                        missing_facts=[],
                        next_question=None,
                        verification_status=verification.status,
                        verification_checks=verification.checks,
                        unsupported_claims=verification.unsupported_claims,
                    ),
                )
                self.conversation_memory_service.persist(db, memory, response)
                return response

        response = await self.rag_service.query(
            db=db,
            question=question,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=route.category,
            namespace=route.selected_namespace,
            system_prompt=system_prompt,
        )
        response.agent_state.mode = "agentic"
        response.agent_state.intent = route.intent
        response.agent_state.selected_categories = route.selected_categories
        response.agent_state.selected_namespace = route.selected_namespace
        response.agent_state.selected_tool = (
            VECTOR_RETRIEVAL_TOOL if route.selected_tool == FEE_RULE_TOOL else route.selected_tool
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
        self.conversation_memory_service.persist(db, memory, response)
        return response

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


def get_agent_service() -> AgentService:
    return AgentService()
