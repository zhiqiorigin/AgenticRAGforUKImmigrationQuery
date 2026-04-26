from functools import lru_cache

from app.core.llm.factory import LLMFactory


class LLMService:
    def __init__(self):
        self._provider = LLMFactory.create()

    @property
    def provider(self) -> str:
        return self._provider.provider

    @property
    def model_name(self) -> str:
        return self._provider.model_name

    async def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        return await self._provider.generate(prompt=prompt, system_prompt=system_prompt)


@lru_cache()
def get_llm_service() -> LLMService:
    return LLMService()

