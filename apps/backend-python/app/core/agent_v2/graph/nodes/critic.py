import json
import re

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.core.agent_v2.runtime.tracing import final_content_message
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from app.core.agent_v2.contracts import (
    AgentIORecord,
    CriticDecision,
    DraftAnswer,
    EvidencePack,
    RetrievalBundle,
    ValidatedRevisionFeedback,
    accepted_evidence_payload,
    citation_reference_payload,
    normalize_reflection_payload,
)
from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.policies.evidence_support import AnswerEvidenceSupport
from app.core.agent_v2.prompts.critic import CRITIC_SYSTEM_PROMPT, build_critic_prompt
from app.core.agent_v2.tools.citations import CitationTools
from app.core.agent_v2.runtime.tracing import trace_node
from app.core.llm.service import LLMService, get_llm_service
from app.core.agent_v2.agents import SafetyReflectionAgent, SafetyReflectionInvocation
from app.core.agent_v2.policies.constrained_fact import ConstrainedFactPolicy
from app.core.agent_v2.policies.constrained_output import ConstrainedOutputPolicy


def apply_safety_reflection(
    decision: CriticDecision,
    reflection: SafetyReflectionInvocation,
) -> CriticDecision:
    """Apply only a refusal or an evidence-linked, validated revision."""

    if reflection.decision.verdict == "refuse":
        return CriticDecision(
            verdict="refuse",
            checks=decision.checks,
            failed_checks=list(
                dict.fromkeys([*decision.failed_checks, "semantic_safety_reflection"])
            ),
            missing_answer_points=decision.missing_answer_points,
            unsupported_claims=decision.unsupported_claims,
            overgeneralized_claims=decision.overgeneralized_claims,
            revision_instruction=reflection.decision.feedback,
        )

    if (
        reflection.decision.verdict != "revise"
        or not reflection.feedback_validated
        or reflection.audit is None
    ):
        return decision

    audit = reflection.audit
    validated_revision = ValidatedRevisionFeedback(
        issue_type=audit.issue_type,
        failed_claim=audit.failed_claim,
        evidence_ids=list(audit.evidence_ids),
        evidence_relation=audit.evidence_relation,
        instruction=reflection.decision.feedback or "",
    )
    return CriticDecision(
        verdict="revise",
        checks=decision.checks,
        failed_checks=list(
            dict.fromkeys([*decision.failed_checks, "semantic_safety_reflection"])
        ),
        missing_answer_points=decision.missing_answer_points,
        unsupported_claims=decision.unsupported_claims,
        overgeneralized_claims=decision.overgeneralized_claims,
        revision_instruction=reflection.decision.feedback,
        validated_revision=validated_revision,
    )


class SemanticReflectionInput(BaseModel):
    missing_answer_points: list[str] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    overgeneralized_claims: list[str] = Field(default_factory=list)


@tool(args_schema=SemanticReflectionInput)
def submit_semantic_reflection(
    missing_answer_points: list[str] | None = None,
    unsupported_claims: list[str] | None = None,
    overgeneralized_claims: list[str] | None = None,
) -> dict:
    """Return bounded semantic omissions and over-generalised claims."""
    return {
        "missing_answer_points": missing_answer_points or [],
        "unsupported_claims": unsupported_claims or [],
        "overgeneralized_claims": overgeneralized_claims or [],
    }


class CriticNode:
    def __init__(
        self,
        *,
        citation_tools: CitationTools | None = None,
        answer_support: AnswerEvidenceSupport | None = None,
        llm_service: LLMService | None = None,
    ):
        self.citation_tools = citation_tools or CitationTools()
        self.answer_support = answer_support or AnswerEvidenceSupport()
        self.llm_service = llm_service or get_llm_service()
        self.safety_reflection_agent = SafetyReflectionAgent(llm_service=self.llm_service)
        self.constrained_output = ConstrainedOutputPolicy()

    @trace_node("critic")
    async def __call__(self, state: AgentV2GraphState) -> dict:
        decision = self.run(
            bundle=state["bundle"],
            evidence_pack=state["evidence_pack"],
            draft=state["draft"],
            retry_count=state.get("retrieval_retry_count", 0),
            revision_count=state.get("answer_revision_count", 0),
        )
        model_message = None
        semantic_reflection_run = False
        semantic_reflection_model_calls = 0
        deterministic_constrained_fact = (
            ConstrainedFactPolicy.warning_code in state["draft"].warnings
        )
        normalized_draft, constrained_output_ready = self.constrained_output.apply(
            draft=state["draft"],
            question=state["question"],
            system_prompt=state.get("system_prompt"),
        )
        deterministic_constrained_output = bool(
            constrained_output_ready
            and normalized_draft.answer.strip()
            and decision.verdict == "approve"
        )
        semantic_review_required = (
            state["draft"].answer_type == "direct"
            and not deterministic_constrained_fact
            and not deterministic_constrained_output
            and decision.verdict in {
            "approve",
            "partial",
            "revise",
            }
        )
        if semantic_review_required:
            semantic_reflection_run = True
            reflection = await self.safety_reflection_agent.reflect(
                question=state["question"],
                draft_answer=state["draft"].answer,
                accepted_evidence=accepted_evidence_payload(
                    state["evidence_pack"].accepted_citations
                ),
                citations=citation_reference_payload(state["draft"].claim_to_citation_ids),
            )
            semantic_reflection_model_calls = reflection.attempt_count
            model_message = reflection.model_message
            decision = apply_safety_reflection(decision, reflection)
        message = AIMessage(
            content=json.dumps(self._decision_payload(decision)),
            name="reflection_agent",
        )
        messages = [final_content_message(model_message, name="reflection_agent")] if model_message else [message]
        reflection_payload = normalize_reflection_payload(
            verdict=decision.verdict,
            feedback=decision.revision_instruction,
        )
        reflection_payload["execution"] = "model" if semantic_reflection_run else "deterministic"
        reflection_payload["llm_call_count"] = semantic_reflection_model_calls
        if deterministic_constrained_output:
            reflection_payload["reason"] = "grounded_constrained_output"
        return {
            "decision": decision,
            "semantic_reflection_run": semantic_reflection_run,
            "messages": messages,
            "agent_io": [
                AgentIORecord(
                    agent="reflection_agent",
                    input={
                        "phase": "draft_reflection",
                        "question": state["question"],
                        "draft_answer": state["draft"].answer,
                        "accepted_evidence": accepted_evidence_payload(
                            state["evidence_pack"].accepted_citations
                        ),
                        "citations": citation_reference_payload(
                            state["draft"].claim_to_citation_ids
                        ),
                    },
                    output=reflection_payload,
                    tool_requests=[],
                )
            ],
        }

    def run(
        self,
        *,
        bundle: RetrievalBundle,
        evidence_pack: EvidencePack,
        draft: DraftAnswer,
        retry_count: int,
        revision_count: int,
    ) -> CriticDecision:
        selected_tool = "fee_rule" if draft.answer_type == "rule_answer" else "hybrid_retrieval"
        matched_rule_id = evidence_pack.matched_rule.rule_id if evidence_pack.matched_rule else None
        verification = self.citation_tools.verify(
            answer=draft.answer,
            citations=evidence_pack.accepted_citations,
            selected_tool=selected_tool,
            matched_rule_id=matched_rule_id,
        )
        if evidence_pack.matched_rule is not None:
            topic_match = True
        else:
            topic_match = evidence_pack.topic_match
        accepted_ids = {citation.source_id for citation in evidence_pack.accepted_citations}
        claim_coverage = bool(draft.claim_to_citation_ids) and all(
            source_ids and set(source_ids) <= accepted_ids
            for source_ids in draft.claim_to_citation_ids.values()
        )
        first_sentence_check = self._first_sentence_grounding_check(
            bundle=bundle,
            evidence_pack=evidence_pack,
            draft=draft,
        )
        checks = {
            "citation_supported": verification.status == "approved",
            "evidence_sufficient": evidence_pack.evidence_sufficiency in {"sufficient", "partial"},
            "answer_points_complete": not evidence_pack.uncovered_answer_points,
            "claim_citation_coverage": claim_coverage,
            "high_risk_claims_supported": verification.status == "approved",
            "first_sentence_grounded": first_sentence_check["passed"],
            "topic_match": topic_match,
            "missing_facts_resolved": not bundle.query_plan.requires_clarification,
        }
        failed = [name for name, passed in checks.items() if not passed and name != "answer_points_complete"]
        unsupported = list(verification.unsupported_claims)
        unsupported.extend(first_sentence_check["unsupported_claims"])
        if not topic_match:
            unsupported.append("accepted evidence is unrelated to the question topic")
        if failed:
            first_sentence_only = set(failed) == {"first_sentence_grounded"}
            if first_sentence_only:
                verdict = "revise" if revision_count == 0 else "partial"
            else:
                verdict = "revise" if revision_count == 0 and checks["evidence_sufficient"] else "refuse"
            return CriticDecision(
                verdict=verdict,
                checks=checks,
                failed_checks=failed,
                missing_answer_points=list(evidence_pack.uncovered_answer_points),
                unsupported_claims=unsupported,
                revision_instruction=self._revision_instruction(failed, [], unsupported),
            )
        verdict = "partial" if evidence_pack.uncovered_answer_points else "approve"
        return CriticDecision(
            verdict=verdict,
            checks=checks,
            missing_answer_points=list(evidence_pack.uncovered_answer_points),
            unsupported_claims=unsupported,
        )

    async def _semantic_review(self, state: AgentV2GraphState) -> tuple[dict[str, list[str]], AIMessage]:
        plan = state["bundle"].query_plan
        requirements = [
            {"id": point.id, "requirement": point.text}
            for point in plan.answer_points[:4]
            if point.id not in state["evidence_pack"].uncovered_answer_points
        ]
        response = await self.llm_service.ainvoke(
            [
                SystemMessage(content=CRITIC_SYSTEM_PROMPT),
                HumanMessage(
                    content=build_critic_prompt(
                        question=state["question"],
                        task_frame={
                            "intent_summary": plan.intent_summary,
                            "intent": plan.intent,
                            "mentioned_entities": plan.mentioned_entities,
                            "retrieval_targets": [
                                {
                                    "query": target.query,
                                    "namespace": target.namespace,
                                    "route_id": target.route_id,
                                    "purpose": target.purpose,
                                    "required": target.required,
                                }
                                for target in plan.retrieval_targets
                            ],
                            "uncovered_answer_points": state["evidence_pack"].uncovered_answer_points,
                        },
                        required_points=requirements,
                        draft=state["draft"].answer,
                        accepted_evidence=[
                            {
                                "source_id": item.source_id,
                                "section": item.section_title,
                                "snippet": item.snippet,
                            }
                            for item in state["evidence_pack"].accepted_citations
                        ],
                        review_focus=self._review_focus(bundle=state["bundle"], draft=state["draft"]),
                    )
                ),
            ],
            tools=[submit_semantic_reflection],
            tool_choice=submit_semantic_reflection.name,
        )
        call = next(
            (item for item in response.tool_calls if item.get("name") == submit_semantic_reflection.name),
            None,
        )
        args = dict(call.get("args") or {}) if call else {}
        return self._validated_semantic_findings(
            args=args,
            requirement_ids={item["id"] for item in requirements},
            requirement_text_by_id={item["id"]: item["requirement"] for item in requirements},
            draft=state["draft"].answer,
        ), response

    def _validated_semantic_findings(
        self,
        *,
        args: dict,
        requirement_ids: set[str],
        requirement_text_by_id: dict[str, str] | None = None,
        draft: str,
    ) -> dict[str, list[str]]:
        requirement_text_by_id = requirement_text_by_id or {}
        missing = [
            str(item)
            for item in args.get("missing_answer_points", [])
            if str(item) in requirement_ids
            and not self._requirement_is_present(
                requirement=requirement_text_by_id.get(str(item)),
                draft=draft,
            )
        ]
        normalized_draft = " ".join(draft.lower().split())
        unsupported = self._validated_exact_claims(
            args.get("unsupported_claims", []),
            draft=draft,
            normalized_draft=normalized_draft,
            allow_first_sentence=True,
        )
        overgeneralized = [
            str(item)
            for item in args.get("overgeneralized_claims", [])
            if 3 <= len(str(item).split()) <= 40
            and " ".join(str(item).lower().split()) in normalized_draft
            and len(" ".join(str(item).split())) < max(1, int(len(" ".join(draft.split())) * 0.6))
        ]
        return {
            "missing_answer_points": list(dict.fromkeys(missing)),
            "unsupported_claims": unsupported,
            "overgeneralized_claims": list(dict.fromkeys(overgeneralized)),
        }

    def _validated_exact_claims(
        self,
        claims: list,
        *,
        draft: str,
        normalized_draft: str,
        allow_first_sentence: bool,
    ) -> list[str]:
        first_sentence = self._first_sentence(draft)
        valid: list[str] = []
        for item in claims:
            claim = str(item)
            normalized_claim = " ".join(claim.lower().split())
            if not (2 <= len(claim.split()) <= 50):
                continue
            if normalized_claim not in normalized_draft:
                continue
            if not allow_first_sentence and len(" ".join(claim.split())) >= max(1, int(len(" ".join(draft.split())) * 0.6)):
                continue
            if normalized_claim == " ".join(draft.lower().split()) and claim.strip() != first_sentence:
                continue
            valid.append(claim)
        return list(dict.fromkeys(valid))

    def _first_sentence(self, draft: str) -> str:
        stripped = " ".join(draft.strip().split())
        if not stripped:
            return ""
        match = re.match(r"^.+?(?:[.!?](?:\s|$)|$)", stripped)
        return match.group(0).strip() if match else stripped

    def _first_sentence_grounding_check(
        self,
        *,
        bundle: RetrievalBundle,
        evidence_pack: EvidencePack,
        draft: DraftAnswer,
    ) -> dict:
        if draft.answer_type != "direct" or not self._is_high_risk_answer(bundle=bundle):
            return {"passed": True, "unsupported_claims": []}

        first_sentence = self._first_sentence(draft.answer)
        if not first_sentence:
            return {"passed": True, "unsupported_claims": []}

        normalized_sentence = " ".join(first_sentence.lower().split())
        evidence_text = " ".join(citation.snippet for citation in evidence_pack.accepted_citations).lower()
        unsupported: list[str] = []

        if evidence_pack.evidence_sufficiency == "sufficient" and self._has_meta_no_evidence_phrase(normalized_sentence):
            unsupported.append(first_sentence)

        has_negative_conclusion = self._has_negative_policy_conclusion(normalized_sentence)
        has_yes_no_conclusion = normalized_sentence.startswith(("yes", "no", "it depends"))

        if has_negative_conclusion and not self._has_negative_policy_support(evidence_text):
            unsupported.append(first_sentence)

        if (has_negative_conclusion or has_yes_no_conclusion) and not self._first_sentence_entities_supported(
            sentence=first_sentence,
            evidence_text=evidence_text,
        ):
            unsupported.append(first_sentence)

        missing_sensitive_values = self._missing_sensitive_values(
            sentence=first_sentence,
            evidence_text=evidence_text,
        )
        if missing_sensitive_values:
            unsupported.append(first_sentence)

        return {
            "passed": not unsupported,
            "unsupported_claims": list(dict.fromkeys(unsupported)),
        }

    def _is_high_risk_answer(self, *, bundle: RetrievalBundle) -> bool:
        plan = bundle.query_plan
        high_risk_kinds = {"fees", "eligibility", "documents", "deadline", "exception", "settlement"}
        answer_point_kinds = {point.kind for point in plan.answer_points}
        if plan.intent in high_risk_kinds or bool(answer_point_kinds & high_risk_kinds):
            return True
        question = self._question_from_bundle(bundle).lower()
        return question.startswith(("can ", "do ", "does ", "is ", "are ", "should ", "must "))

    def _has_meta_no_evidence_phrase(self, normalized_sentence: str) -> bool:
        return any(
            marker in normalized_sentence
            for marker in [
                "there is no information",
                "there's no information",
                "the evidence does not mention",
                "the evidence doesn't mention",
                "the guidance does not mention",
                "the guidance doesn't mention",
                "does not cover",
                "doesn't cover",
            ]
        )

    def _has_negative_policy_conclusion(self, normalized_sentence: str) -> bool:
        return any(
            marker in normalized_sentence
            for marker in [
                "cannot",
                "can't",
                "can not",
                "do not need",
                "don't need",
                "does not need",
                "doesn't need",
                "does not apply",
                "doesn't apply",
                "not eligible",
                "not allowed",
                "not apply",
                "no application",
            ]
        )

    def _has_negative_policy_support(self, evidence_text: str) -> bool:
        return any(
            marker in evidence_text
            for marker in [
                "cannot",
                "can't",
                "can not",
                "must not",
                "do not need",
                "don't need",
                "does not need",
                "doesn't need",
                "does not apply",
                "doesn't apply",
                "do not have to",
                "don't have to",
                "not eligible",
                "not allowed",
                "will not",
                "you'll need to apply",
                "instead of",
            ]
        )

    def _missing_sensitive_values(self, *, sentence: str, evidence_text: str) -> list[str]:
        values = re.findall(r"(?:£|gbp\s*)\s*\d[\d,]*(?:\.\d+)?|\d+\s*(?:days?|weeks?|months?|years?)", sentence.lower())
        normalized_evidence = evidence_text.replace(",", "")
        missing = []
        for value in values:
            normalized_value = value.replace(",", "").strip()
            if normalized_value not in normalized_evidence:
                missing.append(value)
        return missing

    def _first_sentence_entities_supported(self, *, sentence: str, evidence_text: str) -> bool:
        sentence_terms = self._faithfulness_terms(sentence)
        if len(sentence_terms) < 4:
            return True
        evidence_terms = self._faithfulness_terms(evidence_text)
        if not evidence_terms:
            return False
        overlap = sentence_terms & evidence_terms
        return len(overlap) / len(sentence_terms) >= 0.5

    def _faithfulness_terms(self, value: str) -> set[str]:
        stopwords = {
            "about", "after", "also", "apply", "applying", "because", "before", "check",
            "could", "does", "from", "gov", "govuk", "have", "need", "needs", "must",
            "only", "says", "source", "that", "their", "there", "this", "through",
            "visa", "when", "with", "would", "your",
        }
        short_terms = {"eta", "ilr", "euss", "bno", "cas", "brp", "ihs"}
        return {
            token
            for token in re.findall(r"[a-z0-9]+", value.lower())
            if (len(token) >= 4 or token in short_terms) and token not in stopwords
        }

    def _requirement_is_present(self, *, requirement: str | None, draft: str) -> bool:
        if not requirement:
            return False
        stopwords = {
            "answer", "asked", "can", "does", "eligibility", "evidence", "for", "from",
            "need", "next", "requested", "requirement", "the", "user", "visa", "what",
            "when", "with", "you", "your",
        }
        requirement_terms = {
            token
            for token in re.findall(r"[a-z0-9]+", requirement.lower())
            if len(token) >= 3 and token not in stopwords
        }
        draft_terms = set(re.findall(r"[a-z0-9]+", draft.lower()))
        if not requirement_terms:
            return False
        overlap = requirement_terms & draft_terms
        return len(overlap) >= min(2, len(requirement_terms)) and (
            len(overlap) / len(requirement_terms) >= 0.25
        )

    def _merge_semantic(
        self,
        *,
        decision: CriticDecision,
        missing: list[str],
        overgeneralized: list[str],
        revision_count: int,
        unsupported: list[str] | None = None,
    ) -> CriticDecision:
        unsupported = unsupported or []
        if not missing and not unsupported and not overgeneralized:
            return decision
        # Semantic findings are advisory: deterministic evidence failures may
        # refuse, but a second model opinion must not override passing hard checks.
        verdict = "revise" if revision_count == 0 else "partial"
        failed = [*decision.failed_checks]
        if missing:
            failed.append("semantic_completeness")
        if unsupported:
            failed.append("semantic_support")
        if overgeneralized:
            failed.append("conditional_overgeneralization")
        return CriticDecision(
            verdict=verdict,
            checks=decision.checks,
            failed_checks=failed,
            missing_answer_points=[*decision.missing_answer_points, *missing],
            unsupported_claims=[*decision.unsupported_claims, *unsupported],
            overgeneralized_claims=overgeneralized,
            revision_instruction=self._revision_instruction(failed, missing, [*unsupported, *overgeneralized]),
        )

    def _revision_instruction(self, failed: list[str], missing: list[str], claims: list[str]) -> str:
        parts = []
        if failed:
            parts.append(f"Fix failed checks: {', '.join(failed)}.")
        if "first_sentence_grounded" in failed:
            parts.append(
                "Rewrite the first sentence using wording directly supported by accepted evidence; "
                "avoid inverse conclusions unless the evidence states that inverse wording."
            )
        if missing:
            parts.append(f"Add supported required points: {'; '.join(missing)}.")
        if claims:
            parts.append(f"Remove or qualify unsupported claims: {'; '.join(claims)}.")
        return " ".join(parts) or "Revise only the identified unsupported content."

    def _decision_payload(self, decision: CriticDecision) -> dict:
        return {
            "verdict": decision.verdict,
            "checks": decision.checks,
            "failed_checks": decision.failed_checks,
            "missing_answer_points": decision.missing_answer_points,
            "unsupported_claims": decision.unsupported_claims,
            "overgeneralized_claims": decision.overgeneralized_claims,
            "revision_instruction": decision.revision_instruction,
        }

    def _question_from_bundle(self, bundle: RetrievalBundle) -> str:
        if bundle.retrieval_plan.lexical_queries:
            return bundle.retrieval_plan.lexical_queries[0]
        return bundle.retrieval_plan.semantic_queries[0] if bundle.retrieval_plan.semantic_queries else ""

    def _review_focus(self, *, bundle: RetrievalBundle, draft: DraftAnswer) -> dict:
        plan = bundle.query_plan
        high_risk_kinds = {"fees", "eligibility", "documents", "deadline", "exception", "settlement"}
        answer_point_kinds = [point.kind for point in plan.answer_points]
        high_risk = plan.intent in high_risk_kinds or bool(set(answer_point_kinds) & high_risk_kinds)
        return {
            "always_check_first_sentence": draft.answer_type == "direct",
            "high_risk_answer": high_risk,
            "high_risk_items_to_verify": (
                ["amounts", "timeframes", "route names", "documents", "conditions", "exceptions"]
                if high_risk
                else []
            ),
            "answer_point_kinds": answer_point_kinds,
            "intent": plan.intent,
        }
