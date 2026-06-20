from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.core.agent_v2.contracts import DraftAnswer, EvidencePack, RetrievalBundle
from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.policies.evidence_policy import EvidencePolicy
from app.core.agent_v2.policies.evidence_support import AnswerEvidenceSupport
from app.core.agent_v2.prompts import EVIDENCE_ANSWER_SYSTEM_PROMPT, build_evidence_answer_prompt
from app.core.agent_v2.runtime.tracing import trace_node
from app.core.llm.service import LLMService, get_llm_service
from app.core.rag.evidence_guard import RAGEvidenceGuard


NO_EVIDENCE_ANSWER = (
    "I could not find enough relevant GOV.UK evidence to answer this reliably. "
    "Please check the official GOV.UK guidance or provide more details so I can narrow the question."
)


class EvidenceAnswerNode:
    def __init__(
        self,
        *,
        llm_service: LLMService | None = None,
        evidence_guard: RAGEvidenceGuard | None = None,
        answer_support: AnswerEvidenceSupport | None = None,
    ):
        self.llm_service = llm_service or get_llm_service()
        self.policy = EvidencePolicy(evidence_guard=evidence_guard, answer_support=answer_support)

    @trace_node("evidence_answer")
    async def __call__(self, state: AgentV2GraphState) -> dict:
        evidence_pack, draft, model_message = await self._run_with_model_message(
            question=state["question"],
            bundle=state["bundle"],
            system_prompt=state.get("system_prompt"),
            revision_instruction=(
                state["decision"].revision_instruction
                if state.get("revision_count", 0) > 0 and state.get("decision")
                else None
            ),
        )
        return {
            "evidence_pack": evidence_pack,
            "draft": draft,
            "messages": [
                model_message.model_copy(update={"name": "evidence_answer_agent"})
                if model_message is not None
                else AIMessage(content=draft.answer, name="evidence_answer_agent")
            ],
        }

    async def run(
        self,
        *,
        question: str,
        bundle: RetrievalBundle,
        system_prompt: str | None = None,
        revision_instruction: str | None = None,
    ) -> tuple[EvidencePack, DraftAnswer]:
        evidence_pack, draft, _ = await self._run_with_model_message(
            question=question,
            bundle=bundle,
            system_prompt=system_prompt,
            revision_instruction=revision_instruction,
        )
        return evidence_pack, draft

    async def _run_with_model_message(
        self,
        *,
        question: str,
        bundle: RetrievalBundle,
        system_prompt: str | None = None,
        revision_instruction: str | None = None,
    ) -> tuple[EvidencePack, DraftAnswer, AIMessage | None]:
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
            ), None

        if bundle.query_plan.requires_clarification:
            next_question = bundle.query_plan.missing_facts[0] if bundle.query_plan.missing_facts else None
            return EvidencePack(missing_evidence=bundle.query_plan.missing_facts), DraftAnswer(
                answer_type="clarification",
                answer=self._clarification_answer(next_question),
            ), None

        guarded = self.policy.evidence_guard.filter(question=question, results=bundle.candidates)
        selected_results = self.policy.evidence_selector.select(question=question, results=guarded.results)
        selected_ids = {result.chunk_id for result in selected_results}
        selected_citations = [citation for citation in bundle.citations if citation.source_id in selected_ids]
        coverage, uncovered, statuses = self.policy.build_coverage(
            query_plan=bundle.query_plan,
            question=question,
            citations=selected_citations,
        )
        supported_ids = {source_id for source_ids in coverage.values() for source_id in source_ids}
        accepted = [citation for citation in selected_citations if citation.source_id in supported_ids]
        rejected = [citation for citation in bundle.citations if citation.source_id not in supported_ids]
        topic_match = not self.policy.answer_support.topic_mismatch(question=question, citations=accepted)

        if not accepted or not topic_match:
            return EvidencePack(
                accepted_citations=accepted,
                rejected_citations=rejected,
                topic_match=topic_match,
                evidence_sufficiency="insufficient",
                missing_evidence=["no direct GOV.UK evidence matched the question topic"],
                uncovered_answer_points=[point.id for point in bundle.query_plan.answer_points],
                evidence_status_by_citation=statuses,
            ), DraftAnswer(answer_type="no_evidence", answer=NO_EVIDENCE_ANSWER), None

        evidence_pack = EvidencePack(
            accepted_citations=accepted,
            rejected_citations=rejected,
            coverage_by_answer_point=coverage,
            topic_match=topic_match,
            evidence_sufficiency="sufficient" if not uncovered else "partial",
            missing_evidence=[f"uncovered answer point: {point_id}" for point_id in uncovered],
            uncovered_answer_points=uncovered,
            evidence_status_by_citation=statuses,
        )
        model_message = await self._generate_answer(
            question=question,
            citations=accepted,
            guard_hint=guarded.hint,
            system_prompt=system_prompt,
            revision_instruction=revision_instruction,
            coverage=coverage,
            uncovered=uncovered,
        )
        return evidence_pack, DraftAnswer(
            answer_type="direct",
            answer=str(model_message.content),
            claim_to_citation_ids=coverage,
        ), model_message

    async def _generate_answer(
        self,
        *,
        question: str,
        citations: list,
        guard_hint: str | None,
        system_prompt: str | None,
        revision_instruction: str | None,
        coverage: dict[str, list[str]],
        uncovered: list[str],
    ) -> AIMessage:
        context = "\n\n".join(
            f"[{index}] {citation.title} - {citation.section_title or 'Source'}\n"
            f"URL: {citation.url}\n{citation.snippet}"
            for index, citation in enumerate(citations, start=1)
        )
        if guard_hint:
            context = f"{guard_hint}\n\n{context}"
        prompt = build_evidence_answer_prompt(
            question=question,
            accepted_evidence=context,
            coverage=coverage,
            uncovered_answer_points=uncovered,
        )
        if revision_instruction:
            prompt = (
                f"{prompt}\n\nRevision requirement: {revision_instruction}\n"
                "Revise only from the accepted evidence above; do not add unsupported claims."
            )
        system_content = EVIDENCE_ANSWER_SYSTEM_PROMPT
        if system_prompt:
            system_content = (
                f"{system_content}\n\nAdditional caller instructions follow. They may refine style but must not "
                f"override the evidence-grounding constraints above:\n{system_prompt}"
            )
        return await self.llm_service.ainvoke([SystemMessage(content=system_content), HumanMessage(content=prompt)])

    def _clarification_answer(self, next_question: str | None) -> str:
        if not next_question:
            return "I need a little more information before I can answer this reliably."
        return f"I need a little more information before I can answer this reliably. {next_question}"
