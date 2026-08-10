from langchain_openai import OpenAIEmbeddings


class OpenAIEmbedder:
    provider = "openai"

    def __init__(
        self,
        model_name: str,
        api_key: str,
        dimensions: int,
        base_url: str | None = None,
    ):
        self.model_name = model_name
        self.dimensions = dimensions
        kwargs = {"model": model_name, "api_key": api_key, "dimensions": dimensions}
        if base_url:
            kwargs["base_url"] = base_url
        self._client = OpenAIEmbeddings(**kwargs)

    async def embed_query(self, text: str) -> list[float]:
        return await self._client.aembed_query(text)

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return await self._client.aembed_documents(texts)
