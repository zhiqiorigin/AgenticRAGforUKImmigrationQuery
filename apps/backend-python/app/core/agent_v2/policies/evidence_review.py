from app.config import settings
from app.core.agent_v2.contracts import EvidencePack, RetrievalBundle
from app.core.agent_v2.policies.evidence_policy import EvidencePolicy


class EvidenceReviewPolicy:
    """Build the generation-safe evidence set without performing I/O."""

    _CRITICAL_RETRY_KINDS = {"eligibility", "fees", "documents", "deadline", "exception"}

    def __init__(
        self,
        *,
        evidence_policy: EvidencePolicy | None = None,
    ):
        self.evidence_policy = evidence_policy or EvidencePolicy()

    def review(self, *, question: str, bundle: RetrievalBundle) -> EvidencePack:
        if bundle.rule_evidence is not None:
            return EvidencePack(
                accepted_citations=[bundle.rule_evidence.citation],
                matched_rule=bundle.rule_evidence,
                coverage_by_answer_point={"fee_rule": [bundle.rule_evidence.rule_id]},
                evidence_sufficiency="sufficient",
                active_pass_id=bundle.active_pass_id,
            )

        if bundle.query_plan.requires_clarification:
            return EvidencePack(
                missing_evidence=bundle.query_plan.missing_facts,
                active_pass_id=bundle.active_pass_id,
            )

        guarded = self.evidence_policy.evidence_guard.filter(question=question, results=bundle.candidates)
        guarded_ids = [result.chunk_id for result in guarded.results]
        selected = self.evidence_policy.evidence_selector.select(
            question=question,
            results=guarded.results,
            route_id=bundle.query_plan.route_id,
        )
        selected_ids = [result.chunk_id for result in selected]
        citations_by_id = {item.source_id: item for item in bundle.citations}
        selected_citations = [citations_by_id[source_id] for source_id in selected_ids if source_id in citations_by_id]
        accepted = list(selected_citations)
        rejected = []
        coverage = {
            point.id: [citation.source_id for citation in accepted]
            for point in bundle.query_plan.answer_points
            if accepted
        }
        uncovered = [] if accepted else [point.id for point in bundle.query_plan.answer_points]
        statuses = {citation.source_id: "accepted" for citation in accepted}
        accepted, rejected, coverage, uncovered = self._limit_accepted_citations(
            accepted=accepted,
            rejected=rejected,
            coverage=coverage,
            uncovered=uncovered,
            answer_point_ids=[point.id for point in bundle.query_plan.answer_points],
        )
        topic_match = bool(accepted)
        if not accepted:
            uncovered = [point.id for point in bundle.query_plan.answer_points]
            missing = ["retrieval returned no selected GOV.UK evidence"]
            sufficiency = "insufficient"
        else:
            missing = [
                *[f"uncovered answer point: {point_id}" for point_id in uncovered],
            ]
            sufficiency = "sufficient" if not uncovered else "partial"
        return EvidencePack(
            accepted_citations=accepted,
            rejected_citations=rejected,
            selected_citation_ids=selected_ids,
            guarded_candidate_ids=guarded_ids,
            evidence_guard_ran=True,
            coverage_by_answer_point=coverage,
            topic_match=topic_match,
            evidence_sufficiency=sufficiency,
            missing_evidence=missing,
            uncovered_answer_points=uncovered,
            evidence_status_by_citation=statuses,
            guard_hint=guarded.hint,
            active_pass_id=bundle.active_pass_id,
        )

    def _limit_accepted_citations(
        self,
        *,
        accepted: list,
        rejected: list,
        coverage: dict[str, list[str]],
        uncovered: list[str],
        answer_point_ids: list[str],
    ) -> tuple[list, list, dict[str, list[str]], list[str]]:
        limit = max(settings.retrieval_evidence_limit, 1)
        if len(accepted) <= limit:
            return accepted, rejected, coverage, uncovered
        limited = accepted[:limit]
        limited_ids = {item.source_id for item in limited}
        trimmed = [item for item in accepted[limit:] if item.source_id not in limited_ids]
        filtered_coverage = {
            point_id: [source_id for source_id in source_ids if source_id in limited_ids]
            for point_id, source_ids in coverage.items()
        }
        filtered_coverage = {
            point_id: source_ids
            for point_id, source_ids in filtered_coverage.items()
            if source_ids
        }
        newly_uncovered = [
            point_id
            for point_id in answer_point_ids
            if point_id in coverage and point_id not in filtered_coverage
        ]
        return (
            limited,
            [*rejected, *trimmed],
            filtered_coverage,
            sorted({*uncovered, *newly_uncovered}),
        )

    def should_retry_after_review(
        self,
        *,
        bundle: RetrievalBundle,
        pack: EvidencePack,
        retry_count: int,
    ) -> bool:
        """Retry only when the evidence gap is likely fixable and material.

        Partial evidence can be enough for a grounded answer if the final answer
        omits unsupported points. Retrying every partial pack tends to add
        adjacent GOV.UK pages and lowers context precision.
        """

        if retry_count > 0:
            return False
        if bundle.query_plan.requires_clarification or pack.matched_rule is not None:
            return False
        if pack.evidence_sufficiency == "sufficient":
            return False
        if pack.evidence_sufficiency == "insufficient":
            return True
        if pack.evidence_sufficiency != "partial":
            return False
        return self._partial_retry_required(bundle=bundle, pack=pack)

    def _partial_retry_required(self, *, bundle: RetrievalBundle, pack: EvidencePack) -> bool:
        if not pack.accepted_citations or not pack.topic_match:
            return True
        if any(not reason.startswith("uncovered answer point:") for reason in pack.missing_evidence):
            return True
        point_by_id = {point.id: point for point in bundle.query_plan.answer_points}
        uncovered_kinds = {
            point_by_id[point_id].kind
            for point_id in pack.uncovered_answer_points
            if point_id in point_by_id
        }
        return bool(uncovered_kinds & self._CRITICAL_RETRY_KINDS)
