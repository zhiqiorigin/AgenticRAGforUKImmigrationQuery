"""
Configuration management.
"""
from functools import lru_cache
from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""
    
    # Database
    database_url: str = "postgresql://postgres:postgres@localhost:5432/uk_immigration_rag_db"
    redis_url: str = "redis://localhost:6379/0"
    agent_runtime_ttl_seconds: int = 1800
    agent_event_store_backend: str = "memory"
    agent_graph_checkpointer_backend: str = "memory"
    
    # LLM — supports ollama | openai | deepseek
    llm_provider: str = "ollama"
    llm_model: str = "qwen3.5:9b"
    llm_base_url: str = "http://localhost:11434"
    llm_api_key: str = ""
    llm_temperature: float = 0.1
    # DeepSeek v4 supports up to 16K output; set a reasonable cap per invocation.
    llm_max_output_tokens: int = 4096
    llm_reasoning: bool = True
    
    # Embedding
    embedding_provider: str = "ollama"
    embedding_model: str = "nomic-embed-text"
    embedding_base_url: str = "http://localhost:11434"
    embedding_api_key: str = ""
    embedding_dimensions: int = 768

    # Dedicated second-stage reranker
    rerank_provider: str = "qwen_cross_encoder"
    rerank_model: str = "Qwen/Qwen3-Reranker-0.6B"
    rerank_device: str = "auto"
    rerank_max_length: int = 2048
    rerank_batch_size: int = 8

    # RAG defaults
    default_top_k: int = 10
    llm_context_top_k: int = 6
    public_citation_top_k: int = 5
    retrieval_vector_candidate_limit: int = 30
    retrieval_bm25_candidate_limit: int = 40
    retrieval_fusion_candidate_limit: int = 20
    retrieval_rerank_limit: int = 5
    retrieval_evidence_limit: int = 8
    retrieval_max_evidence_per_url: int = 2
    default_chunk_size: int = 1000
    default_chunk_overlap: int = 200
    
    # App
    debug: bool = True
    port: int = 8000
    
    # File Upload
    upload_dir: str = "./uploads"
    max_file_size: int = 52428800  # 50MB
    
    # CORS
    cors_origins: List[str] = [
        "http://localhost:5173",   # Vite dev server
        "http://localhost:3000",   # local BFF
        "http://localhost:3001",   # local BFF (alt port)
        "http://bff:3001",         # Docker Compose internal
    ]

    @field_validator("debug", mode="before")
    @classmethod
    def parse_debug(cls, value):
        if isinstance(value, bool):
            return value
        if value is None:
            return True
        normalized = str(value).strip().lower()
        if normalized in {"1", "true", "yes", "y", "dev", "development", "debug"}:
            return True
        if normalized in {"0", "false", "no", "n", "prod", "production", "release"}:
            return False
        return value
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
