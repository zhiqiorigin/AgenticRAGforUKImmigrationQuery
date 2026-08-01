from functools import lru_cache
from collections.abc import AsyncIterator, Sequence
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.tools import BaseTool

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

    def astream_generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
    ) -> AsyncIterator[str]:
        return self._provider.astream_generate(
            prompt=prompt,
            system_prompt=system_prompt,
        )

    async def ainvoke(
        self,
        messages: Sequence[BaseMessage],
        *,
        tools: Sequence[BaseTool] | None = None,
        tool_choice: str | dict[str, Any] | None = None,
    ) -> AIMessage:
        """Invoke the configured chat model without discarding tool calls."""
        return await self._provider.ainvoke(
            messages,
            tools=tools,
            tool_choice=tool_choice,
        )


@lru_cache()
def get_llm_service() -> LLMService:
    return LLMService()
