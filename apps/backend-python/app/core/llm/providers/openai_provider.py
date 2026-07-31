"""Compatibility import; provider ownership moved to model_providers."""

from app.core.model_providers.adapters.openai_chat import OpenAIProvider

__all__ = ["OpenAIProvider"]
