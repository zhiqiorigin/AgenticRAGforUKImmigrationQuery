from app.config import settings
from app.core.llm.interfaces import LLMProvider
from app.core.model_providers.adapters.deepseek_chat import DeepSeekProvider
from app.core.model_providers.adapters.ollama_chat import OllamaProvider
from app.core.model_providers.adapters.openai_chat import OpenAIProvider


class LLMFactory:
    @staticmethod
    def create() -> LLMProvider:
        provider = settings.llm_provider.lower()
        if provider == "ollama":
            return OllamaProvider(
                settings.llm_model,
                settings.llm_base_url,
                temperature=settings.llm_temperature,
                max_output_tokens=settings.llm_max_output_tokens,
                reasoning=settings.llm_reasoning,
            )
        if provider == "openai":
            return OpenAIProvider(
                settings.llm_model,
                settings.llm_api_key,
                base_url=settings.llm_base_url,
                temperature=settings.llm_temperature,
                max_output_tokens=settings.llm_max_output_tokens,
            )
        if provider == "deepseek":
            return DeepSeekProvider(
                settings.llm_model,
                settings.llm_api_key,
                temperature=settings.llm_temperature,
                max_output_tokens=settings.llm_max_output_tokens,
            )
        raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")
