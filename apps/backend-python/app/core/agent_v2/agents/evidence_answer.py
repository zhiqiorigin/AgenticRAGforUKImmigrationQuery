from __future__ import annotations

from app.core.agent.reflection.answer_support import AnswerEvidenceSupport
from app.core.agent_v2.contracts import DraftAnswer, EvidencePack, RetrievalBundle
from app.core.llm.service import LLMService, get_llm_service
from app.core.rag.evidence_guard import RAGEvidenceGuard
from app.core.rag.prompts import RAG_SYSTEM_PROMPT, build_rag_prompt


NO_EVIDENCE_ANSWER = (
    "I could not find enough relevant GOV.UK evidence to answer this reliably. "
    "Please check the official GOV.UK guidance or provide more details so I can narrow the question."
)


class EvidenceAnswerAgent:
    """Filters evidence and writes a grounded draft answer."""

    def __init__(
        self,
        *,
        llm_service: LLMService | None = None,
        evidence_guard: RAGEvidenceGuard | None = None,
        answer_support: AnswerEvidenceSupport | None = None,
    ):
        self.llm_service = llm_service or get_llm_service()
        self.evidence_guard = evidence_guard or RAGEvidenceGuard()
        self.answer_support = answer_support or AnswerEvidenceSupport()

    async def run(
        self,
        *,
        question: str,
        bundle: RetrievalBundle,
        system_prompt: str | None = None,
    ) -> tuple[EvidencePack, DraftAnswer]:
        if bundle.rule_evidence is not None:
            evidence_pack = EvidencePack(
                accepted_citations=[bundle.rule_evidence.citation],
                matched_rule=bundle.rule_evidence,
                coverage_by_answer_point={"fee_rule": [bundle.rule_evidence.rule_id]},
                topic_match=True,
                evidence_sufficiency="sufficient",
            )
            return evidence_pack, DraftAnswer(
                answer_type="rule_answer",
                answer=bundle.rule_evidence.answer,
                claim_to_citation_ids={"fee_rule": [bundle.rule_evidence.rule_id]},
            )

        if bundle.query_plan.requires_clarification:
            next_question = bundle.query_plan.missing_facts[0] if bundle.query_plan.missing_facts else None
            return EvidencePack(missing_evidence=bundle.query_plan.missing_facts), DraftAnswer(
                answer_type="clarification",
                answer=self._clarification_answer(next_question),
            )

        guarded = self.evidence_guard.filter(question=question, results=bundle.candidates)
        selected_results = guarded.results
        selected_ids = {result.chunk_id for result in selected_results}
        accepted = [citation for citation in bundle.citations if citation.source_id in selected_ids]
        rejected = [citation for citation in bundle.citations if citation.source_id not in selected_ids]
        topic_match = not self.answer_support.topic_mismatch(question=question, citations=accepted)

        if not accepted or not topic_match:
            evidence_pack = EvidencePack(
                accepted_citations=accepted,
                rejected_citations=rejected,
                topic_match=topic_match,
                evidence_sufficiency="insufficient",
                missing_evidence=["no direct GOV.UK evidence matched the question topic"],
            )
            return evidence_pack, DraftAnswer(answer_type="no_evidence", answer=NO_EVIDENCE_ANSWER)

        evidence_pack = EvidencePack(
            accepted_citations=accepted,
            rejected_citations=rejected,
            coverage_by_answer_point=self._coverage_by_answer_point(accepted),
            topic_match=topic_match,
            evidence_sufficiency="sufficient",
        )
        answer = await self._generate_answer(
            question=question,
            citations=accepted,
            guard_hint=guarded.hint,
            system_prompt=system_prompt,
        )
        return evidence_pack, DraftAnswer(
            answer_type="direct",
            answer=answer,
            claim_to_citation_ids={"answer": [citation.source_id for citation in accepted]},
        )

    async def _generate_answer(
        self,
        *,
        question: str,
        citations: list,
        guard_hint: str | None,
        system_prompt: str | None,
    ) -> str:
        context = "\n\n".join(
            f"[{index}] {citation.title} - {citation.section_title or 'Source'}\n"
            f"URL: {citation.url}\n{citation.snippet}"
            for index, citation in enumerate(citations, start=1)
        )
        if guard_hint:
            context = f"{guard_hint}\n\n{context}"
        prompt = build_rag_prompt(question=question, context=context)
        return await self.llm_service.generate(prompt=prompt, system_prompt=system_prompt or RAG_SYSTEM_PROMPT)

    def _coverage_by_answer_point(self, citations: list) -> dict[str, list[str]]:
        return {"answer": [citation.source_id for citation in citations]}

    def _clarification_answer(self, next_question: str | None) -> str:
        if not next_question:
            return "I need a little more information before I can answer this reliably."
        return f"I need a little more information before I can answer this reliably. {next_question}"
