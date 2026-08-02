from collections.abc import AsyncIterator, Sequence
from typing import Any, Protocol

from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.tools import BaseTool


class LLMProvider(Protocol):
    provider: str
    model_name: str

    async def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        ...

    def astream_generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
    ) -> AsyncIterator[str]:
        ...

    def astream_messages(
        self,
        messages: Sequence[BaseMessage],
    ) -> AsyncIterator[str]:
        ...

    async def ainvoke(
        self,
        messages: Sequence[BaseMessage],
        *,
        tools: Sequence[BaseTool] | None = None,
        tool_choice: str | dict[str, Any] | None = None,
    ) -> AIMessage:
        ...
