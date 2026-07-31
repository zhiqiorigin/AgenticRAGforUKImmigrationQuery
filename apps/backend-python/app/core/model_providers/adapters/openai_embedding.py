from langchain_openai import OpenAIEmbeddings


class OpenAIEmbedder:
    provider = "openai"

    def __init__(self, model_name: str, api_key: str, dimensions: int):
        self.model_name = model_name
        self.dimensions = dimensions
        self._client = OpenAIEmbeddings(
            model=model_name,
            api_key=api_key,
            dimensions=dimensions,
        )

    async def embed_query(self, text: str) -> list[float]:
        return await self._client.aembed_query(text)

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return await self._client.aembed_documents(texts)
