from app.core.agent_v2.policies.evidence_support import AnswerEvidenceSupport
from app.core.rag.evidence_guard import RAGEvidenceGuard
from app.core.retrieval.pipeline import RetrievalEvidenceSelector
from app.core.retrieval.support_registry import RouteIntentSupportRegistry
from app.core.agent_v2.contracts import QueryPlan
from app.schemas.citation import Citation


class EvidencePolicy:
    """Shared evidence selection and topic-safety policy for graph nodes."""

    def __init__(
        self,
        *,
        evidence_guard: RAGEvidenceGuard | None = None,
        answer_support: AnswerEvidenceSupport | None = None,
        evidence_selector: RetrievalEvidenceSelector | None = None,
        support_registry: RouteIntentSupportRegistry | None = None,
    ):
        self.evidence_guard = evidence_guard or RAGEvidenceGuard()
        self.answer_support = answer_support or AnswerEvidenceSupport()
        self.evidence_selector = evidence_selector or RetrievalEvidenceSelector()
        self.support_registry = support_registry or RouteIntentSupportRegistry()

    def build_coverage(
        self,
        *,
        query_plan: QueryPlan,
        question: str,
        citations: list[Citation],
    ) -> tuple[dict[str, list[str]], list[str], dict[str, str]]:
        coverage: dict[str, list[str]] = {}
        statuses: dict[str, str] = {}
        for point in query_plan.answer_points:
            supported_ids = []
            for citation in citations:
                status = self.support_registry.classify(
                    category=query_plan.category,
                    question=question,
                    answer_point=point.text,
                    citation=citation,
                    route_id=query_plan.route_id,
                )
                previous = statuses.get(citation.source_id)
                if previous != "supported" or status == "supported":
                    statuses[citation.source_id] = status
                if status == "supported":
                    supported_ids.append(citation.source_id)
            if supported_ids:
                coverage[point.id] = supported_ids
        uncovered = [point.id for point in query_plan.answer_points if point.id not in coverage]
        return coverage, uncovered, statuses
