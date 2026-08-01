"""Compatibility import; provider ownership moved to model_providers."""

from app.core.model_providers.adapters.openai_embedding import OpenAIEmbedder

__all__ = ["OpenAIEmbedder"]
