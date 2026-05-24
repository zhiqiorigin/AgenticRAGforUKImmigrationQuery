"""Two-agent orchestration for the thesis-stage Agentic RAG flow."""

from sqlalchemy.orm import Session

from app.core.agent.components.policy_evidence import PolicyEvidenceAgent
from app.core.agent.components.state import AgentStateBuilder
from app.core.agent.reflection.response_finalizer import AgentResponseFinalizer
from app.core.agent.tools.tool_executor import AgentToolExecutor
from app.core.memory.conversation_memory import ConversationMemory
from app.core.agent.tools.tool_selector import CLARIFICATION_TOOL, FEE_RULE_TOOL
from app.domain.immigration.categories import detect_category
from app.schemas.chat import RAGQueryResponse


class AgentOrchestrator:
    """Coordinates Policy Evidence Agent -> tool execution -> Reflection Agent."""

    def __init__(
        self,
        *,
        state_builder: AgentStateBuilder | None = None,
        policy_evidence_agent: PolicyEvidenceAgent | None = None,
        tool_executor: AgentToolExecutor | None = None,
        response_finalizer: AgentResponseFinalizer | None = None,
    ):
        self.state_builder = state_builder or AgentStateBuilder()
        self.policy_evidence_agent = policy_evidence_agent or PolicyEvidenceAgent()
        self.tool_executor = tool_executor or AgentToolExecutor()
        self.response_finalizer = response_finalizer or AgentResponseFinalizer()

    async def run(
        self,
        *,
        db: Session,
        memory: ConversationMemory,
        question: str,
        top_k: int,
        knowledge_base_id: str | None = None,
        category: str | None = None,
        known_facts: dict | None = None,
        prior_intent: str | None = None,
        system_prompt: str | None = None,
    ) -> RAGQueryResponse:
        # Memory only carries forward when the new turn is still in the same
        # detected category. This avoids mixing facts from unrelated visa routes.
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

        working_state = self.state_builder.build(
            question=question,
            category=route_category,
            known_facts=route_known_facts,
            prior_intent=route_prior_intent,
            asked_missing_facts=asked_missing_facts,
            asked_missing_fact_keys=asked_missing_fact_keys,
        )
        route = self.policy_evidence_agent.plan(working_state)
        selected_tool = self.policy_evidence_agent.select_tool(route)

        # Tool execution is intentionally split from planning. The route says
        # what should happen; the executor is the adapter that talks to rules,
        # RAG, citation verification, and response-building code.
        if selected_tool == CLARIFICATION_TOOL:
            execution = self.tool_executor.execute_clarification(
                question=question,
                route=route,
                selected_tool=selected_tool,
                asked_missing_facts=asked_missing_facts,
                asked_missing_fact_keys=asked_missing_fact_keys,
            )
        elif selected_tool == FEE_RULE_TOOL:
            execution = self.tool_executor.execute_fee_rule(
                question=question,
                route=route,
                selected_tool=selected_tool,
            )
            if execution is None:
                execution = await self.tool_executor.execute_vector_retrieval(
                    db=db,
                    question=question,
                    top_k=top_k,
                    knowledge_base_id=knowledge_base_id,
                    route=route,
                    selected_tool=selected_tool,
                    system_prompt=system_prompt,
                )
        else:
            execution = await self.tool_executor.execute_vector_retrieval(
                db=db,
                question=question,
                top_k=top_k,
                knowledge_base_id=knowledge_base_id,
                route=route,
                selected_tool=selected_tool,
                system_prompt=system_prompt,
            )

        reflection = self.response_finalizer.reflect_answer(
            question=question,
            answer=execution.response.answer,
            citations=execution.response.citations,
            selected_tool=execution.selected_tool,
            matched_rule_id=execution.matched_rule_id,
            extracted_facts=route.extracted_facts,
            missing_evidence=execution.missing_evidence,
        )
        # Reflection is bounded: vector RAG can revise once, deterministic
        # rule/clarification outputs are not rewritten by the LLM.
        self.response_finalizer.finalize_after_reflection(
            response=execution.response,
            reflection=reflection,
            question=question,
            selected_tool=execution.selected_tool,
            matched_rule_id=execution.matched_rule_id,
            extracted_facts=route.extracted_facts,
            allow_revise=execution.allow_revise,
        )
        return execution.response
