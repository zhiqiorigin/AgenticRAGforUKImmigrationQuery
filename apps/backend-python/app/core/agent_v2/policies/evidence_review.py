from app.core.agent_v2.contracts import EvidencePack, RetrievalBundle
from app.core.agent_v2.policies.evidence_adequacy import EvidenceAdequacyEvaluator
from app.core.agent_v2.policies.evidence_policy import EvidencePolicy


class EvidenceReviewPolicy:
    """Build the generation-safe evidence set without performing I/O."""

    def __init__(
        self,
        *,
        evidence_policy: EvidencePolicy | None = None,
        adequacy_evaluator: EvidenceAdequacyEvaluator | None = None,
    ):
        self.evidence_policy = evidence_policy or EvidencePolicy()
        self.adequacy_evaluator = adequacy_evaluator or EvidenceAdequacyEvaluator()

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
        coverage, uncovered, statuses = self.evidence_policy.build_coverage(
            query_plan=bundle.query_plan,
            question=question,
            citations=selected_citations,
        )
        supported_ids = {source_id for source_ids in coverage.values() for source_id in source_ids}
        accepted = [item for item in selected_citations if item.source_id in supported_ids]
        rejected = [item for item in selected_citations if item.source_id not in supported_ids]
        adequacy = self.adequacy_evaluator.evaluate(
            question=question,
            query_plan=bundle.query_plan,
            citations=accepted,
        )
        if adequacy.reasons:
            supported_ids &= adequacy.supported_ids
            accepted = [item for item in accepted if item.source_id in supported_ids]
            rejected = [item for item in selected_citations if item.source_id not in supported_ids]
            coverage = {
                point_id: [source_id for source_id in source_ids if source_id in supported_ids]
                for point_id, source_ids in coverage.items()
            }
            coverage = {point_id: source_ids for point_id, source_ids in coverage.items() if source_ids}
            uncovered = sorted({*uncovered, *adequacy.uncovered_point_ids})
        topic_match = not self.evidence_policy.answer_support.topic_mismatch(
            question=question,
            citations=accepted,
        )
        if not accepted or not topic_match:
            uncovered = [point.id for point in bundle.query_plan.answer_points]
            missing = adequacy.reasons or ["no direct GOV.UK evidence matched the question topic"]
            sufficiency = "insufficient"
        else:
            missing = [
                *adequacy.reasons,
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
