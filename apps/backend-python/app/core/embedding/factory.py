from app.config import settings
from app.core.embedding.interfaces import EmbeddingProvider
from app.core.embedding.providers.ollama_embedder import OllamaEmbedder
from app.core.embedding.providers.openai_embedder import OpenAIEmbedder


class EmbeddingFactory:
    @staticmethod
    def create() -> EmbeddingProvider:
        provider = settings.embedding_provider.lower()
        if provider == "ollama":
            return OllamaEmbedder(
                model_name=settings.embedding_model,
                base_url=settings.embedding_base_url,
                dimensions=settings.embedding_dimensions,
            )
        if provider == "openai":
            return OpenAIEmbedder(
                model_name=settings.embedding_model,
                api_key=settings.embedding_api_key or settings.llm_api_key,
                dimensions=settings.embedding_dimensions,
            )
        raise ValueError(f"Unsupported embedding provider: {settings.embedding_provider}")

