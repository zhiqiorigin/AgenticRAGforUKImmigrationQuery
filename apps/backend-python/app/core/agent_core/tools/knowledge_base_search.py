from __future__ import annotations

from app.core.agent_core.contracts import EvidenceItem
from app.core.agent_core.harness import HarnessRunContext
from app.core.agent_core.tools.schemas import (
    KnowledgeBaseSearchInput,
    KnowledgeBaseSearchOutput,
    ToolError,
)
from app.core.agent_core.tools.catalog import (
    AuthorizationMode,
    SideEffectLevel,
    ToolDefinition,
)
from app.core.retrieval.hybrid_pipeline import HybridRetrievalPipeline


class KnowledgeBaseSearchTool:
    def __init__(self, pipeline: HybridRetrievalPipeline | None = None):
        self._pipeline = pipeline or HybridRetrievalPipeline()

    async def __call__(
        self,
        request: KnowledgeBaseSearchInput,
        context: HarnessRunContext,
    ) -> KnowledgeBaseSearchOutput:
        response = await self._pipeline.search(
            db=context.db,
            query=request.query,
            top_k=context.top_k,
            knowledge_base_id=context.knowledge_base_id,
            category=context.category,
            route_id=request.route_id,
        )
        validated_results = [
            item
            for item in response.results
            if item.url.startswith("https://www.gov.uk/") and item.content.strip()
        ]
        return KnowledgeBaseSearchOutput(
            query=request.query,
            evidence=[
                EvidenceItem(
                    source_id=item.chunk_id,
                    document_id=item.document_id,
                    title=item.title,
                    url=item.url,
                    category=item.category,
                    topic_name=item.topic_name,
                    topic_slug=item.topic_slug,
                    category_path=item.category_path,
                    section_path=item.section_path,
                    section_title=item.section_title,
                    content=item.content,
                    score=item.score,
                )
                for item in validated_results
            ],
            trace={
                **response.trace,
                "search_intent": request.intent,
                "validated_evidence_count": len(validated_results),
            },
        )


def knowledge_base_search_definition(
    executor: KnowledgeBaseSearchTool,
) -> ToolDefinition:
    return ToolDefinition(
        name="knowledge_base_search",
        version="1.0.0",
        description=(
            "Search only the authorized local GOV.UK knowledge base for citable policy "
            "evidence. Use it before answering immigration policy, fee, eligibility, "
            "document, deadline, or process questions and again only when a concrete "
            "evidence gap remains. Do not use it for arbitrary internet search, to "
            "generate a final answer, or to modify data. Supply a concise English query "
            "with the visa route and exact requirement. It returns validated GOV.UK "
            "passages and retrieval-stage metadata. It is read-only and needs no user "
            "confirmation; transient provider failures may be retried by the Harness."
        ),
        input_model=KnowledgeBaseSearchInput,
        output_model=KnowledgeBaseSearchOutput,
        error_model=ToolError,
        allowed_handlers={"basic_qa_react"},
        authorization_mode=AuthorizationMode.NONE,
        side_effect_level=SideEffectLevel.READ_ONLY,
        idempotent=True,
        timeout_seconds=45,
        max_retries=1,
        public_label="Searching GOV.UK guidance",
        owner="retrieval",
        executor=executor,
    )
