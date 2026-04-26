from typing import Protocol


class LLMProvider(Protocol):
    provider: str
    model_name: str

    async def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        ...

