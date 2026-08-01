"""Compatibility import; provider ownership moved to model_providers."""

from app.core.model_providers.adapters.ollama_chat import OllamaProvider

__all__ = ["OllamaProvider"]
