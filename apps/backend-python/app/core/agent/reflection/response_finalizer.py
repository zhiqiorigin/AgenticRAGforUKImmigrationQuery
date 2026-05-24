"""Final answer verification, reflection metadata, and bounded revision."""

from app.core.agent.reflection.candidate import CandidateAnswerFactory
from app.core.agent.reflection.contracts import ReflectionVerdict
from app.core.agent.reflection.evidence import EvidencePackBuilder
from app.core.agent.reflection.reflection import ReflectionAgent
from app.core.verification.citation_verifier import CitationVerifier
from app.schemas.chat import AgentState, RAGQueryResponse


NO_EVIDENCE_ANSWER = (
    "I could not find enough relevant GOV.UK evidence to answer this reliably. "
    "Please check the official GOV.UK guidance or provide more details so I can narrow the question."
)


class AgentResponseFinalizer:
    """Applies citation checks, reflection verdicts, and bounded revision."""

    def __init__(
        self,
        *,
        citation_verifier: CitationVerifier | None = None,
        evidence_pack_builder: EvidencePackBuilder | None = None,
        candidate_answer_factory: CandidateAnswerFactory | None = None,
        reflection_agent: ReflectionAgent | None = None,
    ):
        self.citation_verifier = citation_verifier or CitationVerifier()
        self.evidence_pack_builder = evidence_pack_builder or EvidencePackBuilder()
        self.candidate_answer_factory = candidate_answer_factory or CandidateAnswerFactory()
        self.reflection_agent = reflection_agent or ReflectionAgent()

    def reflect_answer(
        self,
        *,
        question: str,
        answer: str,
        citations: list,
        selected_tool: str | None,
        matched_rule_id: str | None,
        extracted_facts: dict,
        missing_evidence: list[str] | None = None,
    ):
        # Convert the draft answer into a reflection candidate. This keeps the
        # ReflectionAgent independent from API response objects.
        evidence_pack = self.evidence_pack_builder.from_citations(
            citations,
            selected_tool=selected_tool,
            matched_rule_id=matched_rule_id,
            missing_evidence=missing_evidence,
        )
        candidate = self.candidate_answer_factory.build(
            question=question,
            answer=answer,
            citations=citations,
            selected_tool=selected_tool,
            evidence_pack=evidence_pack,
            matched_rule_id=matched_rule_id,
            extracted_facts=extracted_facts,
        )
        return self.reflection_agent.reflect(candidate)

    def finalize_after_reflection(
        self,
        *,
        response: RAGQueryResponse,
        reflection,
        question: str,
        selected_tool: str | None,
        matched_rule_id: str | None,
        extracted_facts: dict,
        allow_revise: bool,
    ) -> None:
        # No evidence is a hard stop: clear citations and return the safe
        # fallback rather than letting an unsupported answer through.
        if reflection.decision == "refuse_no_evidence":
            self._apply_no_evidence_fallback(response)
            self.apply_reflection(response.agent_state, reflection, attempt_count=1)
            return

        if reflection.decision != "revise" or not allow_revise:
            self.apply_reflection(response.agent_state, reflection, attempt_count=1)
            return

        # Only vector-RAG answers can be revised, and only once. If the revised
        # answer still fails reflection, fall back to no-evidence.
        response.answer = self.revise_answer_once(
            citations=response.citations,
            revision_instructions=reflection.revision_instructions,
        )
        verification = self.citation_verifier.verify(
            answer=response.answer,
            citations=response.citations,
            selected_tool=selected_tool,
            matched_rule_id=matched_rule_id,
        )
        response.agent_state.verification_status = verification.status
        response.agent_state.verification_checks = verification.checks
        response.agent_state.unsupported_claims = list(
            dict.fromkeys([*response.agent_state.unsupported_claims, *verification.unsupported_claims])
        )
        revised_reflection = self.reflect_answer(
            question=question,
            answer=response.answer,
            citations=response.citations,
            selected_tool=selected_tool,
            matched_rule_id=matched_rule_id,
            extracted_facts=extracted_facts,
        )
        if revised_reflection.decision in {"refuse_no_evidence", "revise"}:
            self._apply_no_evidence_fallback(response)
            if revised_reflection.decision == "revise":
                revised_reflection = ReflectionVerdict(
                    decision="refuse_no_evidence",
                    checks={
                        **revised_reflection.checks,
                        "evidence_sufficient": False,
                        "unsupported_claims_found": True,
                    },
                    unsupported_claims=list(
                        dict.fromkeys(
                            [
                                *revised_reflection.unsupported_claims,
                                "revised answer still needs unsupported policy claims",
                            ]
                        )
                    ),
                    revision_instructions="Do not revise again; return a no-evidence fallback.",
                )
        self.apply_reflection(response.agent_state, revised_reflection, attempt_count=2)

    def revise_answer_once(
        self,
        *,
        citations: list,
        revision_instructions: str | None,
    ) -> str:
        if not citations:
            return NO_EVIDENCE_ANSWER

        citation_lines = []
        for index, citation in enumerate(citations[:3], start=1):
            section = f" ({citation.section_title})" if citation.section_title else ""
            snippet = citation.snippet.strip()
            citation_lines.append(f"{index}. {citation.title}{section}: {snippet}")

        instruction = revision_instructions or "Keep only claims supported by the attached GOV.UK evidence."
        return (
            "I revised this answer to stay within the available GOV.UK evidence.\n\n"
            f"{instruction}\n\n"
            "Supported evidence:\n"
            + "\n".join(citation_lines)
            + "\n\nPlease check the linked GOV.UK source before relying on this information."
        )

    def apply_reflection(self, agent_state: AgentState, reflection, *, attempt_count: int) -> None:
        agent_state.reflection_verdict = reflection.decision
        agent_state.reflection_checks = reflection.checks
        agent_state.revision_instructions = reflection.revision_instructions
        agent_state.reflection_attempt_count = attempt_count
        agent_state.evidence_sufficiency = (
            "sufficient" if reflection.checks.get("evidence_sufficient") else "insufficient"
        )
        agent_state.next_action = self._next_action_for_reflection(reflection.decision)
        if reflection.unsupported_claims:
            agent_state.unsupported_claims = list(
                dict.fromkeys([*agent_state.unsupported_claims, *reflection.unsupported_claims])
            )

    def _apply_no_evidence_fallback(self, response: RAGQueryResponse) -> None:
        response.answer = NO_EVIDENCE_ANSWER
        response.citations = []
        response.retrieval_count = 0
        response.agent_state.verification_status = "needs_citation"
        response.agent_state.verification_checks = ["no sufficient GOV.UK evidence for final answer"]

    def _next_action_for_reflection(self, decision: str) -> str:
        if decision == "approve":
            return "return"
        if decision == "ask_clarification":
            return "ask_clarification"
        if decision == "refuse_no_evidence":
            return "refuse_no_evidence"
        return "revise"
