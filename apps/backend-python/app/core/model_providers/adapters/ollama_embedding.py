from langchain_ollama import OllamaEmbeddings


class OllamaEmbedder:
    provider = "ollama"

    def __init__(self, model_name: str, base_url: str, dimensions: int):
        self.model_name = model_name
        self.dimensions = dimensions
        self._client = OllamaEmbeddings(model=model_name, base_url=base_url)

    async def embed_query(self, text: str) -> list[float]:
        return await self._client.aembed_query(text)

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return await self._client.aembed_documents(texts)
