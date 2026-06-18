"""Helpers for constructing Agentic RAG response contracts."""

from app.core.agent.components.router import AgentRoute
from app.schemas.chat import AgentState, RAGQueryResponse
from app.schemas.citation import Citation


class AgentResponseBuilder:
    def build(
        self,
        *,
        question: str,
        answer: str,
        citations: list[Citation],
        retrieval_count: int,
        route: AgentRoute,
        selected_tool: str,
        needs_clarification: bool,
        verification_status: str,
        verification_checks: list[str],
        unsupported_claims: list[str],
        matched_rule_id: str | None = None,
        missing_facts: list[str] | None = None,
        asked_missing_facts: list[str] | None = None,
        asked_missing_fact_keys: list[str] | None = None,
        next_question: str | None = None,
    ) -> RAGQueryResponse:
        return RAGQueryResponse(
            question=question,
            answer=answer,
            citations=citations,
            retrieval_count=retrieval_count,
            agent_state=AgentState(
                mode="agentic",
                needs_clarification=needs_clarification,
                intent=route.intent,
                selected_categories=route.selected_categories,
                alternate_categories=route.alternate_categories,
                selected_topic_slug=route.topic_slug,
                selected_topic_name=route.topic_name,
                selected_topics=route.selected_topics,
                selected_namespace=route.selected_namespace,
                alternate_namespaces=route.alternate_namespaces,
                selected_tool=selected_tool,
                matched_rule_id=matched_rule_id,
                extracted_facts=route.extracted_facts,
                missing_facts=missing_facts or [],
                asked_missing_facts=asked_missing_facts or [],
                asked_missing_fact_keys=asked_missing_fact_keys or [],
                next_question=next_question,
                verification_status=verification_status,
                verification_checks=verification_checks,
                unsupported_claims=unsupported_claims,
            ),
        )
