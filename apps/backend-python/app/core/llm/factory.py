from app.config import settings
from app.core.llm.interfaces import LLMProvider
from app.core.llm.providers.deepseek_provider import DeepSeekProvider
from app.core.llm.providers.ollama_provider import OllamaProvider
from app.core.llm.providers.openai_provider import OpenAIProvider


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
            return OpenAIProvider(settings.llm_model, settings.llm_api_key, temperature=settings.llm_temperature)
        if provider == "deepseek":
            return DeepSeekProvider(settings.llm_model, settings.llm_api_key, temperature=settings.llm_temperature)
        raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")
