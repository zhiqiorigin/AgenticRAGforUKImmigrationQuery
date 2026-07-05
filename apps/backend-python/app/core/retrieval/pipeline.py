from __future__ import annotations

from dataclasses import dataclass
import re
from typing import TYPE_CHECKING

from app.config import settings
from app.core.retrieval.route_registry import DEFAULT_ROUTE_REGISTRY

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
        route_id: str | None = None,
    ) -> list[RetrievalResult]:
        evidence_limit = limit if limit is not None else self.config.evidence_limit
        if evidence_limit <= 0:
            return []
        ranked = sorted(
            enumerate(results),
            key=lambda item: (
                self._selection_score(question=question, result=item[1], route_id=route_id),
                -item[0],
            ),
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

    def _selection_score(
        self,
        *,
        question: str,
        result: RetrievalResult,
        route_id: str | None = None,
    ) -> float:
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
        return (
            result.score
            + overlap_boost
            + intent_boost
            + self._route_identity_boost(route_id, evidence_text)
            + self._constraint_support_boost(question_text=question_text, evidence_text=evidence_text)
        )

    def _route_identity_boost(self, route_id: str | None, evidence_text: str) -> float:
        if not route_id:
            return 0.0
        if f"/{route_id}" in evidence_text:
            return 1.0
        definition = DEFAULT_ROUTE_REGISTRY.get(route_id)
        if definition and any(marker.lower() in evidence_text for marker in definition.title_markers):
            return 0.8
        return 0.0

    def _constraint_support_boost(self, *, question_text: str, evidence_text: str) -> float:
        boost = 0.0
        if (
            "skilled worker" in question_text
            and "switch" in question_text
            and any(term in question_text for term in ["visitor", "visit visa", "standard visitor"])
        ):
            if any(term in evidence_text for term in ["visit visa", "visitor visa", "standard visitor"]) and any(
                term in evidence_text for term in ["cannot apply", "not be able to apply", "must leave"]
            ):
                boost += 2.0
            if "apply to switch to a skilled worker visa" in evidence_text and not any(
                term in evidence_text for term in ["visit visa", "visitor visa", "standard visitor", "cannot apply"]
            ):
                boost -= 1.0

        if any(term in question_text for term in ["egate", "egates", "border control", "passport control"]):
            if any(term in evidence_text for term in ["/uk-border-control", "at border control", "border control"]):
                boost += 1.2
            if "egate" in question_text and "egate" in evidence_text:
                boost += 0.8
            if any(term in evidence_text for term in ["/evisa", "travel with your evisa", "visitor in transit"]):
                boost -= 1.3

        if any(term in question_text for term in ["immigration health surcharge", " ihs ", "health surcharge"]):
            if "/healthcare-immigration-application/how-much-pay" in evidence_text:
                boost += 1.6
            if any(term in evidence_text for term in ["how much you have to pay", "per year"]) and any(
                term in evidence_text for term in ["student", "immigration health surcharge", "health surcharge"]
            ):
                boost += 1.0
            if "refund" in evidence_text and not any(term in question_text for term in ["refund", "refunded"]):
                boost -= 1.2

        if "right of abode" in question_text:
            if "/right-of-abode" in evidence_text:
                boost += 1.6
            if "certificate of entitlement" in evidence_text:
                boost += 0.8
            if any(term in evidence_text for term in ["british national overseas", "bno", "uk ancestry visa"]):
                boost -= 1.0

        return boost

    def _terms(self, value: str) -> set[str]:
        stopwords = {"apply", "can", "does", "for", "from", "have", "need", "the", "visa", "what", "with"}
        return {
            token
            for token in re.findall(r"[a-z0-9]+", value)
            if len(token) >= 4 and token not in stopwords
        }
