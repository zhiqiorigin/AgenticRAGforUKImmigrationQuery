from __future__ import annotations

import asyncio
from functools import lru_cache
from time import perf_counter

from sqlalchemy.orm import Session

from app.config import settings
from app.core.agent_core.context import ContextBuilder, ConversationContext, ConversationTurn
from app.core.agent_core.checkpoint import InMemoryCheckpointStore
from app.core.agent_core.contracts import AgentImageAttachment, AgentRunRequest
from app.core.agent_core.harness import AgentHarness, HarnessRunContext
from app.core.agent_core.tools.knowledge_base_search import (
    KnowledgeBaseSearchTool,
    knowledge_base_search_definition,
)
from app.core.agent_core.react import BasicQAReActHandler
from app.core.agent_core.prompts import CORE_SYSTEM_PROMPT_VERSION
from app.core.agent_core.router import (
    ModelDomainRouteAgent,
    RouteAgent,
    WorkflowHandlerRegistry,
)
from app.core.agent_core.tools.catalog import build_tool_catalog
from app.core.agent_core.application_assistant import ApplicationAssistantHandler
from app.core.agent_core.general_qa import GeneralQAHandler
from app.core.agent_core.graph import AgentCoreGraph
from app.core.agent_core.redis_persistence import (
    RedisPublicEventStore,
    RedisRunCheckpointStore,
    build_redis_client,
)
from app.core.agent_core.runtime.events import configure_public_event_store
from app.core.agent_core.tools.application_context import (
    application_case_search_definition,
    application_change_propose_definition,
    application_context_read_definition,
)
from app.core.agent_core.tools.application_review import (
    application_template_resolve_definition,
    success_pattern_search_definition,
    template_compare_definition,
)
from app.core.memory.conversation_memory import ConversationMemoryService
from app.core.model_providers.registry import ModelProviderRegistry, get_model_provider_registry
from app.core.model_providers.observability import RunUsageRecorder, bind_run_usage
from app.domain.immigration.categories import detect_category
from app.schemas.chat import AgentState, RAGQueryResponse
from app.schemas.citation import Citation


class AgentCoreService:
    """Single public facade for routing, handlers, tools and response assembly."""

    def __init__(
        self,
        *,
        providers: ModelProviderRegistry | None = None,
        memory: ConversationMemoryService | None = None,
        route_agent: RouteAgent | None = None,
        workflows: WorkflowHandlerRegistry | None = None,
        handler: BasicQAReActHandler | None = None,
        knowledge_search: KnowledgeBaseSearchTool | None = None,
        checkpoints: InMemoryCheckpointStore | None = None,
    ):
        self.providers = providers or get_model_provider_registry()
        self.memory = memory or ConversationMemoryService()
        self.route_agent = route_agent or ModelDomainRouteAgent(self.providers.chat)
        self.workflows = workflows or WorkflowHandlerRegistry()
        self.context_builder = ContextBuilder()
        self._redis_client = None
        self._langgraph_checkpointer_context = None
        self.checkpoints = checkpoints or self._build_run_checkpoint_store()
        search_tool = knowledge_search or KnowledgeBaseSearchTool()
        self.catalog = build_tool_catalog(
            [
                knowledge_base_search_definition(search_tool),
                application_case_search_definition(),
                application_context_read_definition(),
                application_change_propose_definition(),
                application_template_resolve_definition(),
                success_pattern_search_definition(),
                template_compare_definition(),
            ]
        )
        self.harness = AgentHarness(self.catalog)
        self.basic_qa = handler or BasicQAReActHandler(
            chat=self.providers.chat,
            harness=self.harness,
            context_builder=self.context_builder,
            checkpoints=self.checkpoints,
        )
        self.application_assistant = ApplicationAssistantHandler(
            self.harness,
            self.providers.chat,
        )
        self.general_qa = GeneralQAHandler(self.providers.chat)
        if workflows is None:
            self.workflows.register("application", self.application_assistant)
        self.graph = AgentCoreGraph(
            route_agent=self.route_agent,
            basic_qa=self.basic_qa,
            application_assistant=self.application_assistant,
            general_qa=self.general_qa,
            workflows=self.workflows,
        )

    def _build_run_checkpoint_store(self):
        if settings.agent_event_store_backend != "redis":
            return InMemoryCheckpointStore()
        self._redis_client = build_redis_client(settings.redis_url)
        event_store = RedisPublicEventStore(
            self._redis_client,
            ttl_seconds=settings.agent_runtime_ttl_seconds,
        )
        configure_public_event_store(event_store)
        return RedisRunCheckpointStore(
            self._redis_client,
            ttl_seconds=settings.agent_runtime_ttl_seconds,
        )

    async def initialize_persistence(self) -> None:
        """Enable durable stores after FastAPI has initialized its dependencies."""

        if self._redis_client is not None:
            self._redis_client.ping()
        if settings.agent_graph_checkpointer_backend != "postgres":
            return
        try:
            from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
        except ImportError as exc:
            raise RuntimeError(
                "PostgreSQL LangGraph checkpointing requires langgraph-checkpoint-postgres"
            ) from exc
        self._langgraph_checkpointer_context = AsyncPostgresSaver.from_conn_string(
            settings.database_url
        )
        checkpointer = await self._langgraph_checkpointer_context.__aenter__()
        await checkpointer.setup()
        self.graph.configure_checkpointer(checkpointer)

    async def shutdown_persistence(self) -> None:
        if self._langgraph_checkpointer_context is not None:
            await self._langgraph_checkpointer_context.__aexit__(None, None, None)
            self._langgraph_checkpointer_context = None
        if self._redis_client is not None:
            self._redis_client.close()

    async def query(
        self,
        *,
        db: Session,
        question: str,
        knowledge_base_id: str | None = None,
        conversation_id: str | None = None,
        user_id: str | None = None,
        case_id: str | None = None,
        run_id: str | None = None,
        application_context: dict | None = None,
        image_attachments: list | None = None,
    ) -> RAGQueryResponse:
        started = perf_counter()
        memory = self.memory.load(db, conversation_id)
        current_category = detect_category(question) or memory.category
        use_memory = bool(memory.category and current_category == memory.category)
        confirmed_facts = memory.known_facts if use_memory else {}
        request_values = {
            "question": question,
            "knowledge_base_id": knowledge_base_id,
            "conversation_id": conversation_id,
            "user_id": user_id,
            "case_id": case_id,
            "category": current_category,
            "known_facts": confirmed_facts,
            "prior_intent": memory.prior_intent if use_memory else None,
            "application_context": application_context,
            "image_attachments": self._normalize_image_attachments(
                image_attachments or []
            ),
        }
        if run_id:
            request_values["run_id"] = run_id
        request = AgentRunRequest(**request_values)
        conversation = self._conversation_context(memory, confirmed_facts, use_memory)
        envelope = self.checkpoints.load(
            request.run_id,
            prompt_version=CORE_SYSTEM_PROMPT_VERSION,
            tool_catalog_version="1",
            provider_version=f"{self.providers.chat.provider}:{self.providers.chat.model_name}",
        )
        if envelope is None:
            envelope = self.context_builder.build(
                request=request,
                conversation=conversation,
            )
        elif envelope.request.question != request.question:
            raise ValueError("A resumed run must use the original question")
        usage_recorder = RunUsageRecorder(request.run_id)
        with bind_run_usage(usage_recorder):
            async with asyncio.timeout(request.budget.deadline_seconds):
                graph_state = await self.graph.ainvoke(
                    envelope=envelope,
                    runtime=HarnessRunContext(
                        run_id=request.run_id,
                        handler_id="unrouted",
                        db=db,
                        top_k=settings.retrieval_evidence_limit,
                        knowledge_base_id=knowledge_base_id,
                        category=current_category,
                        user_id=user_id,
                        case_id=case_id,
                        application_context=application_context,
                    ),
                )
            result = graph_state["result"]
            route = graph_state["route"]
        citations = [
            Citation(
                source_id=item.source_id,
                title=item.title,
                url=item.url,
                category=item.category,
                topic_name=item.topic_name,
                topic_slug=item.topic_slug,
                category_path=item.category_path,
                section_path=item.section_path,
                section_title=item.section_title,
                snippet=item.content[:1200],
                score=item.score,
            )
            for item in result.evidence
        ]
        response = RAGQueryResponse(
            question=question,
            answer=result.answer,
            citations=citations,
            retrieval_count=len(result.evidence),
            agent_state=AgentState(
                mode=(
                    "vision"
                    if request.image_attachments and result.application_task_mode is None
                    else "agentic"
                ),
                intent=request.prior_intent,
                selected_categories=[current_category] if current_category else [],
                selected_tool=(
                    result.tool_calls[-1].get("tool") if result.tool_calls else None
                ),
                extracted_facts=confirmed_facts,
                evidence_sufficiency=(
                    "sufficient"
                    if result.cursor.evidence_gate_status == "accepted"
                    else "insufficient"
                ),
                next_action=result.working_state.next_action,
                tool_calls=result.tool_calls,
                retrieval_trace=result.retrieval_traces,
                evidence_pack_summary={
                    "accepted_source_count": len(result.evidence),
                    "gaps": result.working_state.evidence_gaps,
                    "context_hash": envelope.context_hash,
                },
                evidence_gate_verdict=result.cursor.evidence_gate_status,
                termination_reason=result.termination_reason,
                retry_count=sum(max(0, item.get("attempts", 1) - 1) for item in result.tool_calls),
                run_trace={
                    "schema_version": "agent-core-run.v1",
                    "run_id": request.run_id,
                    "route": result.route.model_dump(mode="json"),
                    "iterations": result.working_state.iteration,
                    "duration_ms": round((perf_counter() - started) * 1000, 3),
                    "prompt_version": CORE_SYSTEM_PROMPT_VERSION,
                    "tool_catalog_version": "1",
                },
                token_usage=usage_recorder.totals(),
            ),
            application_proposal_draft=result.application_proposal_draft,
            selected_application_case_ref=result.selected_application_case_ref,
            application_task_mode=result.application_task_mode,
            application_case_selection=result.application_case_selection,
            private_observability={
                "schemaVersion": "agent-run-usage.v1",
                "handler": route.handler_id,
                "route": route.route.value,
                "durationMs": round((perf_counter() - started) * 1000, 3),
                "usageVerified": bool(usage_recorder.calls)
                and all(call.usage_verified for call in usage_recorder.calls),
                "modelCalls": [call.public_dict() for call in usage_recorder.calls],
                "toolCallCount": len(result.tool_calls),
                "retrievalCount": len(result.retrieval_traces),
                "budget": {
                    "maxIterations": request.budget.max_iterations,
                    "maxToolCalls": request.budget.max_tool_calls,
                    "maxRetries": request.budget.max_tool_retries,
                    "deadlineSeconds": request.budget.deadline_seconds,
                },
            },
        )
        self.memory.persist(db, memory, response)
        return response

    @staticmethod
    def _normalize_image_attachments(
        attachments: list,
    ) -> list[AgentImageAttachment]:
        return [
            AgentImageAttachment.model_validate(
                attachment.model_dump(mode="python")
                if hasattr(attachment, "model_dump")
                else attachment
            )
            for attachment in attachments
        ]

    @staticmethod
    def _conversation_context(memory, confirmed_facts: dict, include: bool) -> ConversationContext:
        if not include:
            return ConversationContext(confirmed_facts=confirmed_facts)
        pairs: list[ConversationTurn] = []
        pending_user: str | None = None
        for turn in memory.recent_turns:
            if turn.role == "user":
                pending_user = turn.content
            elif pending_user is not None:
                pairs.append(ConversationTurn(user=pending_user, assistant=turn.content))
                pending_user = None
        return ConversationContext(
            recent_turns=pairs[-4:],
            confirmed_facts=confirmed_facts,
        )


@lru_cache()
def get_agent_core_service() -> AgentCoreService:
    return AgentCoreService()
