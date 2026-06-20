from __future__ import annotations

from dataclasses import dataclass
import re
from typing import TYPE_CHECKING

from app.config import settings

if TYPE_CHECKING:
    from app.core.retrieval.service import RetrievalResult


@dataclass(frozen=True)
class RetrievalPipelineConfig:
    vector_candidate_limit: int = settings.retrieval_vector_candidate_limit
    bm25_candidate_limit: int = settings.retrieval_bm25_candidate_limit
    rerank_limit: int = settings.retrieval_rerank_limit
    evidence_limit: int = settings.retrieval_evidence_limit
    max_evidence_per_url: int = settings.retrieval_max_evidence_per_url

    def __post_init__(self) -> None:
        for name, value in self.__dict__.items():
            if value < 1:
                raise ValueError(f"{name} must be at least 1")


class RetrievalEvidenceSelector:
    """Apply the configured final evidence budget with source diversity."""

    def __init__(self, config: RetrievalPipelineConfig | None = None):
        self.config = config or RetrievalPipelineConfig()

    def select(
        self,
        *,
        question: str,
        results: list[RetrievalResult],
        limit: int | None = None,
    ) -> list[RetrievalResult]:
        evidence_limit = limit if limit is not None else self.config.evidence_limit
        if evidence_limit <= 0:
            return []
        ranked = sorted(
            enumerate(results),
            key=lambda item: (self._selection_score(question=question, result=item[1]), -item[0]),
            reverse=True,
        )
        selected: list[RetrievalResult] = []
        deferred: list[RetrievalResult] = []
        url_counts: dict[str, int] = {}
        for _, result in ranked:
            if url_counts.get(result.url, 0) >= self.config.max_evidence_per_url:
                deferred.append(result)
                continue
            selected.append(result)
            url_counts[result.url] = url_counts.get(result.url, 0) + 1
            if len(selected) == evidence_limit:
                return selected
        for result in deferred:
            selected.append(result)
            if len(selected) == evidence_limit:
                break
        return selected

    def _selection_score(self, *, question: str, result: RetrievalResult) -> float:
        question_text = question.lower()
        evidence_text = " ".join(
            [
                result.title,
                result.section_title or "",
                " ".join(result.category_path),
                " ".join(result.section_path),
                result.content,
            ]
        ).lower()
        question_terms = self._terms(question_text)
        evidence_terms = self._terms(evidence_text)
        overlap_boost = min(len(question_terms & evidence_terms) * 0.6, 1.8)
        intent_boost = 0.0
        if any(marker in question_text for marker in ["fee", "fees", "cost", "how much"]):
            if any(marker in evidence_text for marker in ["fee", "fees", "cost", "how much"]):
                intent_boost += 0.5
        if any(marker in question_text for marker in ["document", "documents", "passport"]):
            if any(marker in evidence_text for marker in ["document", "documents", "passport"]):
                intent_boost += 0.35
        return result.score + overlap_boost + intent_boost

    def _terms(self, value: str) -> set[str]:
        stopwords = {"apply", "can", "does", "for", "from", "have", "need", "the", "visa", "what", "with"}
        return {
            token
            for token in re.findall(r"[a-z0-9]+", value)
            if len(token) >= 4 and token not in stopwords
        }
