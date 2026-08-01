from __future__ import annotations

import asyncio
import math
from collections.abc import Callable, Sequence
from threading import Lock
from typing import Any

from app.core.model_providers.protocols import (
    RerankDocument,
    RerankScore,
)


class QwenCrossEncoderRerankProvider:
    """Lazy local Cross-Encoder adapter for the dedicated Qwen reranker."""

    provider = "qwen-cross-encoder"

    def __init__(
        self,
        *,
        model_name: str,
        device: str = "auto",
        max_length: int = 2048,
        batch_size: int = 8,
        model_factory: Callable[..., Any] | None = None,
    ):
        self.model_name = model_name
        self._device = device
        self._max_length = max_length
        self._batch_size = batch_size
        self._model_factory = model_factory
        self._model: Any | None = None
        self._model_lock = Lock()

    async def rerank(
        self,
        *,
        query: str,
        documents: Sequence[RerankDocument],
    ) -> list[RerankScore]:
        if not documents:
            return []
        return await asyncio.to_thread(self._rerank_sync, query, documents)

    def _rerank_sync(
        self,
        query: str,
        documents: Sequence[RerankDocument],
    ) -> list[RerankScore]:
        pairs = [
            (query, f"{document.title}\n\n{document.content}")
            for document in documents
        ]
        with self._model_lock:
            model = self._load_model()
            raw_scores = model.predict(
                pairs,
                batch_size=self._batch_size,
                show_progress_bar=False,
                convert_to_numpy=True,
            )
        values = raw_scores.tolist() if hasattr(raw_scores, "tolist") else list(raw_scores)
        if len(values) != len(documents):
            raise ValueError("Reranker returned an unexpected number of scores")

        scores: list[RerankScore] = []
        for document, value in zip(documents, values, strict=True):
            if isinstance(value, (list, tuple)):
                if len(value) != 1:
                    raise ValueError("Reranker score must be a scalar")
                value = value[0]
            score = float(value)
            if not math.isfinite(score):
                raise ValueError("Reranker score must be finite")
            scores.append(
                RerankScore(
                    document_id=document.id,
                    score=self._sigmoid(score),
                )
            )
        return scores

    @staticmethod
    def _sigmoid(value: float) -> float:
        if value >= 0:
            factor = math.exp(-value)
            return 1 / (1 + factor)
        factor = math.exp(value)
        return factor / (1 + factor)

    def _load_model(self):
        if self._model is not None:
            return self._model

        factory = self._model_factory
        if factory is None:
            try:
                from sentence_transformers import CrossEncoder
            except ImportError as exc:
                raise RuntimeError(
                    "sentence-transformers is required for the Qwen reranker"
                ) from exc
            factory = CrossEncoder

        options: dict[str, Any] = {"max_length": self._max_length}
        if self._device != "auto":
            options["device"] = self._device
        self._model = factory(self.model_name, **options)
        return self._model
