from functools import lru_cache

from app.core.embedding.factory import EmbeddingFactory


class EmbeddingService:
    def __init__(self):
        self._provider = EmbeddingFactory.create()

    @property
    def provider(self) -> str:
        return self._provider.provider

    @property
    def model_name(self) -> str:
        return self._provider.model_name

    @property
    def dimensions(self) -> int:
        return self._provider.dimensions

    async def embed_query(self, text: str) -> list[float]:
        return await self._provider.embed_query(text)

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return await self._provider.embed_documents(texts)


@lru_cache()
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService()

