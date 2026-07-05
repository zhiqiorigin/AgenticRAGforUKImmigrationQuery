import json
import re

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from app.core.agent_v2.contracts import AgentIORecord, CriticDecision, DraftAnswer, EvidencePack, RetrievalBundle
from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.policies.evidence_support import AnswerEvidenceSupport
from app.core.agent_v2.prompts.critic import CRITIC_SYSTEM_PROMPT, build_critic_prompt
from app.core.agent_v2.tools.citations import CitationTools
from app.core.agent_v2.runtime.tracing import trace_node
from app.core.llm.service import LLMService, get_llm_service


class SemanticReflectionInput(BaseModel):
    missing_answer_points: list[str] = Field(default_factory=list)
    overgeneralized_claims: list[str] = Field(default_factory=list)


@tool(args_schema=SemanticReflectionInput)
def submit_semantic_reflection(
    missing_answer_points: list[str] | None = None,
    overgeneralized_claims: list[str] | None = None,
) -> dict:
    """Return bounded semantic omissions and over-generalised claims."""
    return {
        "missing_answer_points": missing_answer_points or [],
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
        if decision.verdict == "partial" and state["draft"].answer_type == "direct":
            semantic, model_message = await self._semantic_review(state)
            decision = self._merge_semantic(
                decision=decision,
                missing=semantic["missing_answer_points"],
                overgeneralized=semantic["overgeneralized_claims"],
                revision_count=state.get("answer_revision_count", 0),
            )
        message = AIMessage(
            content=json.dumps(self._decision_payload(decision)),
            name="reflection_agent",
        )
        messages = [model_message.model_copy(update={"name": "reflection_agent"})] if model_message else [message]
        return {
            "decision": decision,
            "messages": messages,
            "agent_io": [
                AgentIORecord(
                    agent="critic",
                    input={
                        "draft_answer_type": state["draft"].answer_type,
                        "accepted_evidence_count": len(state["evidence_pack"].accepted_citations),
                        "evidence_sufficiency": state["evidence_pack"].evidence_sufficiency,
                        "uncovered_answer_points": state["evidence_pack"].uncovered_answer_points,
                        "revision_count": state.get("answer_revision_count", 0),
                        "retry_count": state.get("retrieval_retry_count", 0),
                    },
                    output=self._decision_payload(decision)
                    | {
                        "orchestrator_action": (
                            "revise_answer"
                            if decision.verdict == "revise" and state.get("answer_revision_count", 0) == 0
                            else "finish"
                        )
                    },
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
        selected_tool = "fee_rule" if draft.answer_type == "rule_answer" else "vector_retrieval"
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
            topic_match = evidence_pack.topic_match and not self.answer_support.topic_mismatch(
                question=self._question_from_bundle(bundle),
                citations=evidence_pack.accepted_citations,
            )
        accepted_ids = {citation.source_id for citation in evidence_pack.accepted_citations}
        claim_coverage = bool(draft.claim_to_citation_ids) and all(
            source_ids and set(source_ids) <= accepted_ids
            for source_ids in draft.claim_to_citation_ids.values()
        )
        checks = {
            "citation_supported": verification.status == "approved",
            "evidence_sufficient": evidence_pack.evidence_sufficiency in {"sufficient", "partial"},
            "answer_points_complete": not evidence_pack.uncovered_answer_points,
            "claim_citation_coverage": claim_coverage,
            "high_risk_claims_supported": verification.status == "approved",
            "topic_match": topic_match,
            "missing_facts_resolved": not bundle.query_plan.requires_clarification,
        }
        failed = [name for name, passed in checks.items() if not passed and name != "answer_points_complete"]
        unsupported = list(verification.unsupported_claims)
        if not topic_match:
            unsupported.append("accepted evidence is unrelated to the question topic")
        if failed:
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
        overgeneralized = [
            str(item)
            for item in args.get("overgeneralized_claims", [])
            if 3 <= len(str(item).split()) <= 40
            and " ".join(str(item).lower().split()) in normalized_draft
            and len(" ".join(str(item).split())) < max(1, int(len(" ".join(draft.split())) * 0.6))
        ]
        return {
            "missing_answer_points": list(dict.fromkeys(missing)),
            "overgeneralized_claims": list(dict.fromkeys(overgeneralized)),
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
    ) -> CriticDecision:
        if not missing and not overgeneralized:
            return decision
        # Semantic findings are advisory: deterministic evidence failures may
        # refuse, but a second model opinion must not override passing hard checks.
        verdict = "revise" if revision_count == 0 else "partial"
        failed = [*decision.failed_checks]
        if missing:
            failed.append("semantic_completeness")
        if overgeneralized:
            failed.append("conditional_overgeneralization")
        return CriticDecision(
            verdict=verdict,
            checks=decision.checks,
            failed_checks=failed,
            missing_answer_points=[*decision.missing_answer_points, *missing],
            unsupported_claims=decision.unsupported_claims,
            overgeneralized_claims=overgeneralized,
            revision_instruction=self._revision_instruction(failed, missing, overgeneralized),
        )

    def _revision_instruction(self, failed: list[str], missing: list[str], claims: list[str]) -> str:
        parts = []
        if failed:
            parts.append(f"Fix failed checks: {', '.join(failed)}.")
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
        return bundle.retrieval_plan.semantic_queries[0] if bundle.retrieval_plan.semantic_queries else ""
