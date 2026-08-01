"""Compatibility import; provider ownership moved to model_providers."""

from app.core.model_providers.adapters.ollama_embedding import OllamaEmbedder

__all__ = ["OllamaEmbedder"]
