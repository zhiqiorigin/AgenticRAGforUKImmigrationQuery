from typing import Protocol


class EmbeddingProvider(Protocol):
    provider: str
    model_name: str
    dimensions: int

    async def embed_query(self, text: str) -> list[float]:
        ...

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        ...

