import re

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.core.agent_v2.runtime.tracing import final_content_message

from app.core.agent_v2.contracts import (
    AgentIORecord,
    AnswerContract,
    DraftAnswer,
    EvidencePack,
    RetrievalBundle,
    ValidatedRevisionFeedback,
    accepted_evidence_payload,
    citation_reference_payload,
)
from app.core.agent_v2.context import EvidenceAnswerContextBuilder
from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.policies.evidence_policy import EvidencePolicy
from app.core.agent_v2.policies.evidence_review import EvidenceReviewPolicy
from app.core.agent_v2.policies.answer_contract import build_answer_contract
from app.core.agent_v2.policies.evidence_support import AnswerEvidenceSupport
from app.core.agent_v2.policies.constrained_fact import ConstrainedFactPolicy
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
        constrained_fact_policy: ConstrainedFactPolicy | None = None,
    ):
        self.llm_service = llm_service or get_llm_service()
        self.policy = EvidencePolicy(evidence_guard=evidence_guard, answer_support=answer_support)
        self.review_policy = EvidenceReviewPolicy(evidence_policy=self.policy)
        self.context_builder = context_builder or EvidenceAnswerContextBuilder()
        self.constrained_fact_policy = constrained_fact_policy or ConstrainedFactPolicy()

    @trace_node("evidence_answer")
    async def __call__(self, state: AgentV2GraphState) -> dict:
        decision = state.get("decision")
        revision_instruction = None
        if state.get("answer_revision_count", 0) > 0 and decision is not None:
            revision_instruction = self.format_revision_instruction(
                decision.revision_instruction,
                decision.validated_revision,
            )
        evidence_pack, draft, model_message = await self._run_with_model_message(
            question=state["question"],
            bundle=state["bundle"],
            evidence_pack=state.get("evidence_pack"),
            system_prompt=state.get("system_prompt"),
            revision_instruction=revision_instruction,
            previous_draft=state.get("previous_draft"),
        )
        return {
            "evidence_pack": evidence_pack,
            "draft": draft,
            "messages": [
                final_content_message(model_message, name="evidence_answer_agent")
                if model_message is not None
                else AIMessage(content=draft.answer, name="evidence_answer_agent")
            ],
            "agent_io": [
                AgentIORecord(
                    agent="evidence_answer_agent",
                    input={
                        "phase": "draft_answer_generation",
                        "original_query": state["question"],
                        "rewritten_query": (
                            state["bundle"].retrieval_plan.semantic_queries[0]
                            if state["bundle"].retrieval_plan.semantic_queries
                            else state["question"]
                        ),
                        "route": state["bundle"].query_plan.category or "what-you-need-to-do",
                        "revision_count": state.get("answer_revision_count", 0),
                        "previous_draft": (
                            state["previous_draft"].answer
                            if state.get("previous_draft") is not None
                            else None
                        ),
                        "revision_instruction": revision_instruction,
                    },
                    output={
                        "draft_answer": draft.answer,
                        "llm_call_count": 1 if model_message is not None else 0,
                        "accepted_evidence": accepted_evidence_payload(evidence_pack.accepted_citations),
                        "citations": citation_reference_payload(draft.claim_to_citation_ids),
                    },
                    tool_requests=[],
                )
            ],
        }

    @staticmethod
    def format_revision_instruction(
        instruction: str | None,
        validated: ValidatedRevisionFeedback | None,
    ) -> str | None:
        if validated is None:
            return instruction
        evidence_ids = ", ".join(validated.evidence_ids)
        return (
            "Validated revision target:\n"
            f"- issue_type: {validated.issue_type}\n"
            f"- exact_failed_claim: {validated.failed_claim}\n"
            f"- accepted_evidence_ids: {evidence_ids}\n"
            f"- evidence_relation: {validated.evidence_relation}\n"
            f"- instruction: {validated.instruction or instruction or ''}\n"
            "Modify only the failed claim or its directly dependent sentence. "
            "Preserve every other supported statement and citation."
        )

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

        constrained_fact = self.constrained_fact_policy.extract(
            question=question,
            system_prompt=system_prompt,
            citations=evidence_pack.accepted_citations,
        )
        if constrained_fact is not None:
            return evidence_pack, constrained_fact.draft, None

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
            table_row = self._fee_table_row(question=question, snippet=snippet)
            if table_row is not None:
                return table_row
            sentence = self._fee_fact_sentence(snippet)
            if sentence is None:
                continue
            if "free to apply" in sentence.lower() or "no fee" in sentence.lower():
                return sentence
            if self._has_money_amount(sentence):
                if any(term in question_text for term in ["how much", "fee", "cost", "money", "budget"]):
                    return sentence
        return None

    def _fee_table_row(self, *, question: str, snippet: str) -> str | None:
        """Select one question-matching fee row instead of returning a whole table."""

        pound = chr(163)
        rows: list[tuple[int, int, list[str]]] = []
        question_terms = self._fee_match_terms(question)
        for index, line in enumerate(snippet.splitlines()):
            if "|" not in line or not self._has_money_amount(line):
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|") if cell.strip()]
            if len(cells) < 2:
                continue
            row_terms = self._fee_match_terms(" ".join(cells))
            overlap = len(question_terms & row_terms)
            extra_terms = len(row_terms - question_terms)
            rows.append((overlap * 100 - extra_terms, -index, cells))
        if not rows:
            return None
        _, _, cells = max(rows, key=lambda item: (item[0], item[1]))
        amount = next(
            (
                match.group(0)
                for cell in cells
                if (match := re.search(rf"(?:{re.escape(pound)}|GBP)\s*[0-9][0-9,]*", cell, flags=re.IGNORECASE))
            ),
            None,
        )
        if amount is None:
            return None
        label = cells[0]
        detail = next((cell for cell in cells[1:] if cell != amount and amount not in cell), None)
        return f"{label}: {amount}{f' ({detail})' if detail else ''}."

    @staticmethod
    def _fee_match_terms(value: str) -> set[str]:
        stopwords = {
            "according", "cited", "cost", "fee", "fees", "for", "gov", "how",
            "in", "is", "much", "of", "pounds", "snapshot", "the", "to", "up",
            "what", "year", "years",
        }
        return {
            token
            for token in re.findall(r"[a-z0-9]+", value.lower())
            if len(token) > 1 and token not in stopwords
        }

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
