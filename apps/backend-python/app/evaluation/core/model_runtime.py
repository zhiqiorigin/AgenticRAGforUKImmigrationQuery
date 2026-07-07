from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from app.config import settings
from app.core.llm.service import get_llm_service
from app.core.rag.service import get_rag_service


@contextmanager
def model_settings(provider: str | None, model: str | None) -> Iterator[None]:
    """Temporarily select an evaluation model and invalidate cached services."""

    old_provider, old_model = settings.llm_provider, settings.llm_model
    if provider:
        settings.llm_provider = provider
    if model:
        settings.llm_model = model
    _clear_model_service_caches()
    try:
        yield
    finally:
        settings.llm_provider, settings.llm_model = old_provider, old_model
        _clear_model_service_caches()


def _clear_model_service_caches() -> None:
    get_llm_service.cache_clear()
    get_rag_service.cache_clear()
