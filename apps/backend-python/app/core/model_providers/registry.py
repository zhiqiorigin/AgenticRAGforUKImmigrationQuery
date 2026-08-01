from __future__ import annotations

from functools import lru_cache

from app.config import settings
from app.core.embedding.service import get_embedding_service
from app.core.llm.service import get_llm_service
from app.core.model_providers.adapters.qwen_reranker import (
    QwenCrossEncoderRerankProvider,
)
from app.core.model_providers.protocols import (
    ChatModelProvider,
    EmbeddingModelProvider,
    RerankModelProvider,
)


class ModelProviderRegistry:
    """Single capability-oriented provider registry for runtime consumers."""

    def __init__(
        self,
        *,
        chat: ChatModelProvider | None = None,
        embedding: EmbeddingModelProvider | None = None,
        rerank: RerankModelProvider | None = None,
    ):
        self.chat = chat or get_llm_service()
        self.embedding = embedding or get_embedding_service()
        self.rerank = rerank or self._build_rerank_provider()

    @staticmethod
    def _build_rerank_provider() -> RerankModelProvider:
        if settings.rerank_provider != "qwen_cross_encoder":
            raise ValueError(
                f"Unsupported rerank provider: {settings.rerank_provider}"
            )
        return QwenCrossEncoderRerankProvider(
            model_name=settings.rerank_model,
            device=settings.rerank_device,
            max_length=settings.rerank_max_length,
            batch_size=settings.rerank_batch_size,
        )


@lru_cache()
def get_model_provider_registry() -> ModelProviderRegistry:
    return ModelProviderRegistry()
