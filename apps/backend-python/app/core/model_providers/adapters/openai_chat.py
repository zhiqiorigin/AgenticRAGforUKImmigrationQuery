from collections.abc import AsyncIterator, Sequence
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.tools import BaseTool
from langchain_openai import ChatOpenAI


class OpenAIProvider:
    provider = "openai"

    def __init__(
        self,
        model_name: str,
        api_key: str,
        base_url: str | None = None,
        *,
        temperature: float = 0.1,
    ):
        self.model_name = model_name
        kwargs = {"model": model_name, "api_key": api_key, "temperature": temperature}
        if base_url:
            kwargs["base_url"] = base_url
        self._client = ChatOpenAI(**kwargs)

    async def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))
        response = await self.ainvoke(messages)
        return str(response.content)

    async def astream_generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
    ) -> AsyncIterator[str]:
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))
        async for chunk in self._client.astream(messages):
            text = self._content_text(chunk.content)
            if text:
                yield text

    async def ainvoke(
        self,
        messages: Sequence[BaseMessage],
        *,
        tools: Sequence[BaseTool] | None = None,
        tool_choice: str | dict[str, Any] | None = None,
    ) -> AIMessage:
        model = self._client
        if tools:
            bind_kwargs = {"tool_choice": tool_choice} if tool_choice is not None else {}
            model = model.bind_tools(list(tools), **bind_kwargs)
        response = await model.ainvoke(list(messages))
        if not isinstance(response, AIMessage):
            raise TypeError(f"Expected AIMessage, received {type(response).__name__}")
        return response

    @staticmethod
    def _content_text(content: Any) -> str:
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            return "".join(
                str(item.get("text", ""))
                for item in content
                if isinstance(item, dict)
            )
        return ""
