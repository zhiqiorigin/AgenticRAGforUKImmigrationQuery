from app.core.model_providers.adapters.openai_chat import OpenAIProvider


class DeepSeekProvider(OpenAIProvider):
    provider = "deepseek"

    def __init__(self, model_name: str, api_key: str, *, temperature: float = 0.1):
        super().__init__(
            model_name=model_name,
            api_key=api_key,
            base_url="https://api.deepseek.com",
            temperature=temperature,
        )
