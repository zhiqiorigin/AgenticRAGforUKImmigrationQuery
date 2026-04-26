from app.core.llm.providers.openai_provider import OpenAIProvider


class DeepSeekProvider(OpenAIProvider):
    provider = "deepseek"

    def __init__(self, model_name: str, api_key: str):
        super().__init__(
            model_name=model_name,
            api_key=api_key,
            base_url="https://api.deepseek.com",
        )

