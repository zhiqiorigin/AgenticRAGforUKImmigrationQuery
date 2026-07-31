from __future__ import annotations

from dataclasses import replace

from app.core.model_providers.protocols import RerankDocument, RerankModelProvider
from app.core.retrieval.service import RetrievalResult


class NeuralReranker:
    def __init__(self, provider: RerankModelProvider):
        self._provider = provider

    async def rerank(
        self,
        *,
        query: str,
        results: list[RetrievalResult],
    ) -> tuple[list[RetrievalResult], dict]:
        if not results:
            return [], {"candidate_count": 0, "degraded": False}
        try:
            scores = await self._provider.rerank(
                query=query,
                documents=[
                    RerankDocument(
                        id=item.chunk_id,
                        title=item.title,
                        content=item.content,
                    )
                    for item in results
                ],
            )
            score_by_id = {item.document_id: item.score for item in scores}
            reranked = [
                replace(item, score=round(score_by_id[item.chunk_id], 6))
                for item in results
            ]
            reranked.sort(key=lambda item: item.score, reverse=True)
            return reranked, {
                "candidate_count": len(results),
                "provider": self._provider.provider,
                "model": self._provider.model_name,
                "degraded": False,
            }
        except Exception as exc:
            # RRF order remains a safe, deterministic degradation. The error
            # class is traceable without exposing provider response content.
            return list(results), {
                "candidate_count": len(results),
                "provider": self._provider.provider,
                "model": self._provider.model_name,
                "degraded": True,
                "error_type": type(exc).__name__,
            }
