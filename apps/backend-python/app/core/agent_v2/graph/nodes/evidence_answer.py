import re

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.core.agent_v2.runtime.tracing import final_content_message

from app.core.agent_v2.contracts import AgentIORecord, AnswerContract, DraftAnswer, EvidencePack, RetrievalBundle
from app.core.agent_v2.context import EvidenceAnswerContextBuilder
from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.policies.evidence_policy import EvidencePolicy
from app.core.agent_v2.policies.evidence_review import EvidenceReviewPolicy
from app.core.agent_v2.policies.answer_contract import build_answer_contract
from app.core.agent_v2.policies.evidence_support import AnswerEvidenceSupport
from app.core.agent_v2.prompts import (
    EVIDENCE_ANSWER_SYSTEM_PROMPT,
    NO_EVIDENCE_ANSWER,
    build_evidence_answer_prompt,
)
from app.core.agent_v2.runtime.tracing import trace_node
from app.core.llm.service import LLMService, get_llm_service
from app.core.rag.evidence_guard import RAGEvidenceGuard


class EvidenceAnswerNode:
    def __init__(
        self,
        *,
        llm_service: LLMService | None = None,
        evidence_guard: RAGEvidenceGuard | None = None,
        answer_support: AnswerEvidenceSupport | None = None,
        context_builder: EvidenceAnswerContextBuilder | None = None,
    ):
        self.llm_service = llm_service or get_llm_service()
        self.policy = EvidencePolicy(evidence_guard=evidence_guard, answer_support=answer_support)
        self.review_policy = EvidenceReviewPolicy(evidence_policy=self.policy)
        self.context_builder = context_builder or EvidenceAnswerContextBuilder()

    @trace_node("evidence_answer")
    async def __call__(self, state: AgentV2GraphState) -> dict:
        evidence_pack, draft, model_message = await self._run_with_model_message(
            question=state["question"],
            bundle=state["bundle"],
            evidence_pack=state.get("evidence_pack"),
            system_prompt=state.get("system_prompt"),
            revision_instruction=(
                state["decision"].revision_instruction
                if state.get("answer_revision_count", 0) > 0 and state.get("decision")
                else None
            ),
            previous_draft=state.get("previous_draft"),
        )
        return {
            "evidence_pack": evidence_pack,
            "draft": draft,
            "messages": [
                final_content_message(model_message, name="policy_evidence_agent")
                if model_message is not None
                else AIMessage(content=draft.answer, name="policy_evidence_agent")
            ],
            "agent_io": [
                AgentIORecord(
                    agent="policy_evidence_agent",
                    input={
                        "phase": "draft_answer_generation",
                        "question": state["question"],
                        "intent": state["bundle"].query_plan.intent,
                        "intent_summary": state["bundle"].query_plan.intent_summary,
                        "accepted_evidence_count": len(evidence_pack.accepted_citations),
                        "evidence_sufficiency": evidence_pack.evidence_sufficiency,
                        "uncovered_answer_points": evidence_pack.uncovered_answer_points,
                        "revision_instruction": (
                            state["decision"].revision_instruction
                            if state.get("answer_revision_count", 0) > 0 and state.get("decision")
                            else None
                        ),
                    },
                    output={
                        "answer_type": draft.answer_type,
                        "claim_to_citation_ids": draft.claim_to_citation_ids,
                        "warnings": draft.warnings,
                    },
                    tool_requests=[],
                )
            ],
        }

    async def run(
        self,
        *,
        question: str,
        bundle: RetrievalBundle,
        system_prompt: str | None = None,
        revision_instruction: str | None = None,
        evidence_pack: EvidencePack | None = None,
        previous_draft: DraftAnswer | None = None,
    ) -> tuple[EvidencePack, DraftAnswer]:
        evidence_pack, draft, _ = await self._run_with_model_message(
            question=question,
            bundle=bundle,
            evidence_pack=evidence_pack,
            system_prompt=system_prompt,
            revision_instruction=revision_instruction,
            previous_draft=previous_draft,
        )
        return evidence_pack, draft

    async def _run_with_model_message(
        self,
        *,
        question: str,
        bundle: RetrievalBundle,
        system_prompt: str | None = None,
        revision_instruction: str | None = None,
        evidence_pack: EvidencePack | None = None,
        previous_draft: DraftAnswer | None = None,
    ) -> tuple[EvidencePack, DraftAnswer, AIMessage | None]:
        evidence_pack = evidence_pack or self.review_policy.review(question=question, bundle=bundle)
        if evidence_pack.matched_rule is not None:
            return evidence_pack, DraftAnswer(
                answer_type="rule_answer",
                answer=evidence_pack.matched_rule.answer,
                claim_to_citation_ids={"fee_rule": [evidence_pack.matched_rule.rule_id]},
            ), None

        if bundle.query_plan.requires_clarification:
            next_question = bundle.query_plan.missing_facts[0] if bundle.query_plan.missing_facts else None
            return EvidencePack(missing_evidence=bundle.query_plan.missing_facts), DraftAnswer(
                answer_type="clarification",
                answer=self._clarification_answer(next_question),
            ), None

        if not evidence_pack.accepted_citations or not evidence_pack.topic_match:
            return evidence_pack, DraftAnswer(answer_type="no_evidence", answer=NO_EVIDENCE_ANSWER), None

        fee_answer = self._extractive_fee_answer(
            question=question,
            citations=evidence_pack.accepted_citations,
            intent=bundle.query_plan.intent,
        )
        if fee_answer is not None:
            return evidence_pack, DraftAnswer(
                answer_type="direct",
                answer=fee_answer,
                claim_to_citation_ids={
                    "fee_fact": [citation.source_id for citation in evidence_pack.accepted_citations if citation.source_id]
                },
            ), None

        answer_contract = build_answer_contract(query_plan=bundle.query_plan, evidence_pack=evidence_pack)
        model_message = await self._generate_answer(
            question=question,
            citations=evidence_pack.accepted_citations,
            guard_hint=evidence_pack.guard_hint,
            system_prompt=system_prompt,
            revision_instruction=revision_instruction,
            coverage=evidence_pack.coverage_by_answer_point,
            uncovered=evidence_pack.uncovered_answer_points,
            answer_contract=answer_contract,
            previous_draft=previous_draft,
            task_frame={
                "intent_summary": bundle.query_plan.intent_summary,
                "intent": bundle.query_plan.intent,
                "mentioned_entities": bundle.query_plan.mentioned_entities,
                "retrieval_targets": [
                    {
                        "query": target.query,
                        "namespace": target.namespace,
                        "route_id": target.route_id,
                        "purpose": target.purpose,
                        "required": target.required,
                    }
                    for target in bundle.query_plan.retrieval_targets
                ],
            },
        )
        return evidence_pack, DraftAnswer(
            answer_type="direct",
            answer=str(model_message.content),
            claim_to_citation_ids=evidence_pack.coverage_by_answer_point,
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
        answer_contract: AnswerContract,
        previous_draft: DraftAnswer | None,
        task_frame: dict | None,
    ) -> AIMessage:
        context = self.context_builder.build(
            question=question,
            citations=citations,
            coverage=coverage,
            answer_contract=answer_contract,
        )
        if guard_hint:
            context = f"{guard_hint}\n\n{context}"
        prompt = build_evidence_answer_prompt(
            question=question,
            accepted_evidence=context,
            task_frame=task_frame,
            coverage=coverage,
            uncovered_answer_points=uncovered,
            answer_requirements=[
                {
                    "id": item.id,
                    "requirement": item.requirement_text,
                    "priority": item.priority,
                    "evidence_ids": item.evidence_ids,
                }
                for item in answer_contract.requirements
            ],
            previous_draft=previous_draft.answer if previous_draft else None,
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

    def _extractive_fee_answer(self, *, question: str, citations: list, intent: str) -> str | None:
        if intent != "fees":
            return None

        question_text = question.lower()
        for citation in citations:
            snippet = self._clean_fee_snippet(str(getattr(citation, "snippet", "") or ""))
            if not snippet:
                continue
            sentence = self._fee_fact_sentence(snippet)
            if sentence is None:
                continue
            if "free to apply" in sentence.lower() or "no fee" in sentence.lower():
                return sentence
            if self._has_money_amount(sentence):
                if any(term in question_text for term in ["how much", "fee", "cost", "money", "budget"]):
                    return sentence
        return None

    def _fee_fact_sentence(self, snippet: str) -> str | None:
        for sentence in re.split(r"(?<=[.!?])\s+", snippet):
            candidate = sentence.strip(" \t\r\n|")
            if not candidate:
                continue
            if self._has_money_amount(candidate) or re.search(
                r"\b(?:free to apply|free application|no fee|there is no fee|without paying a fee)\b",
                candidate,
                flags=re.IGNORECASE,
            ):
                return candidate.rstrip(".") + "."
        return None

    def _has_money_amount(self, text: str) -> bool:
        pound = chr(163)
        return bool(re.search(r"(?:" + re.escape(pound) + r"|GBP)\s*[0-9][0-9,]*", text, flags=re.IGNORECASE))

    def _clean_fee_snippet(self, text: str) -> str:
        pound = chr(163)
        return (
            text.replace(chr(0x62E2), pound)
            .replace("GBP", pound)
            .replace("gbp", pound)
            .replace("\u9394?", pound)
            .replace("\u95b3\u30e6\u7367", "'r")
            .replace("\u95b3\u30e6\u7368", "'s")
            .replace("\u95b3\u30e6\u735f", "'ll")
        )
