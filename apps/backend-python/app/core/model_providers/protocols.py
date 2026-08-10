from __future__ import annotations

from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.tools import BaseTool


class ChatModelProvider(Protocol):
    provider: str
    model_name: str

    async def generate(self, prompt: str, system_prompt: str | None = None) -> str: ...

    def astream_generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
    ) -> AsyncIterator[str]: ...

    def astream_messages(
        self,
        messages: Sequence[BaseMessage],
    ) -> AsyncIterator[str]: ...

    async def ainvoke(
        self,
        messages: Sequence[BaseMessage],
        *,
        tools: Sequence[BaseTool] | None = None,
        tool_choice: str | dict[str, Any] | None = None,
    ) -> AIMessage: ...


class EmbeddingModelProvider(Protocol):
    provider: str
    model_name: str
    dimensions: int

    async def embed_query(self, text: str) -> list[float]: ...

    async def embed_documents(self, texts: list[str]) -> list[list[float]]: ...


@dataclass(frozen=True)
class RerankDocument:
    id: str
    title: str
    content: str


@dataclass(frozen=True)
class RerankScore:
    document_id: str
    score: float


class RerankModelProvider(Protocol):
    provider: str
    model_name: str

    async def rerank(
        self,
        *,
        query: str,
        documents: Sequence[RerankDocument],
    ) -> list[RerankScore]: ...
