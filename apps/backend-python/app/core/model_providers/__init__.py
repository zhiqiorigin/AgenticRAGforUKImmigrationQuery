"""Provider capability boundary used by the Agent Core and retrieval runtime."""

from app.core.model_providers.protocols import (
    ChatModelProvider,
    EmbeddingModelProvider,
    RerankDocument,
    RerankModelProvider,
    RerankScore,
)
__all__ = [
    "ChatModelProvider",
    "EmbeddingModelProvider",
    "ModelProviderRegistry",
    "RerankDocument",
    "RerankModelProvider",
    "RerankScore",
    "get_model_provider_registry",
]


def __getattr__(name: str):
    if name in {"ModelProviderRegistry", "get_model_provider_registry"}:
        from app.core.model_providers.registry import (
            ModelProviderRegistry,
            get_model_provider_registry,
        )

        return {
            "ModelProviderRegistry": ModelProviderRegistry,
            "get_model_provider_registry": get_model_provider_registry,
        }[name]
    raise AttributeError(name)
