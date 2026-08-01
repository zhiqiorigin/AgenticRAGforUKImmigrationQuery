from __future__ import annotations

import pytest
from langchain_core.messages import AIMessage
from pydantic import ValidationError

from app.core.agent_v2.agents.query_planning import (
    QueryPlanningAgent,
    build_topic_ownership_guide,
    select_govuk_directory,
    submit_retrieval_rewrite,
)
from app.core.agent_v2.agents.safety_reflection import (
    SafetyReflectionAgent,
    SafetyReflectionInvocation,
)
from app.core.agent_v2.agents.retrieval_reflection import RetrievalReflectionAgent
from app.core.agent_v2.contracts import (
    CriticDecision,
    QueryPlan,
    RetrievalReflectionDecisionV1,
    RouteRewriteDecisionV1,
    SafetyReflectionAuditV1,
    SafetyReflectionDecisionV1,
)
from app.core.agent_v2.graph.nodes.critic import apply_safety_reflection
from app.core.agent_v2.graph.nodes.evidence_answer import EvidenceAnswerNode
from app.core.agent_v2.graph.nodes.simple_retrieval_planning import SimpleRetrievalPlanningNode
from app.core.agent_v2.policies.tool_policy import build_tool_queue
from app.core.agent_v2.policies.query_planning import QueryPlanningPolicy


@pytest.fixture
def anyio_backend():
    return "asyncio"


class WorkflowLLM:
    def __init__(
        self,
        *,
        route="student-visas",
        rewrite="Student visa maintenance funds",
        verdict="approve",
        feedback=None,
        issue_type=None,
        failed_claim=None,
        evidence_ids=None,
        evidence_relation=None,
    ):
        self.route = route
        self.rewrite = rewrite
        self.verdict = verdict
        self.feedback = feedback
        defaults = {
            "approve": ("none", "", [], "supported"),
            "revise": (
                "unsupported_certainty",
                "This guarantees approval",
                ["evidence-1"],
                "unsupported",
            ),
            "refuse": ("unsafe_assistance", "", [], "unsafe"),
        }
        default_issue, default_claim, default_ids, default_relation = defaults[verdict]
        self.issue_type = issue_type or default_issue
        self.failed_claim = default_claim if failed_claim is None else failed_claim
        self.evidence_ids = default_ids if evidence_ids is None else evidence_ids
        self.evidence_relation = evidence_relation or default_relation
        self.calls = []

    async def ainvoke(self, messages, *, tools=None, tool_choice=None):
        self.calls.append({"messages": messages, "tool_choice": tool_choice})
        if tool_choice == "select_govuk_directory":
            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "select_govuk_directory",
                        "args": {"route": self.route},
                        "id": "route-1",
                    }
                ],
            )
        if tool_choice == "submit_retrieval_rewrite":
            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "submit_retrieval_rewrite",
                        "args": {"rewritten_query": self.rewrite},
                        "id": "rewrite-1",
                    }
                ],
            )
        return AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "submit_safety_reflection",
                    "args": {
                        "verdict": self.verdict,
                        "feedback": self.feedback or "",
                        "issue_type": self.issue_type,
                        "failed_claim": self.failed_claim,
                        "evidence_ids": self.evidence_ids,
                        "evidence_relation": self.evidence_relation,
                    },
                    "id": "reflection-1",
                }
            ],
        )


def test_minimal_workflow_contracts_reject_extra_fields():
    with pytest.raises(ValidationError):
        RouteRewriteDecisionV1.model_validate(
            {"route": "student-visas", "rewritten_query": "Student visa", "confidence": "high"}
        )
    with pytest.raises(ValidationError):
        SafetyReflectionDecisionV1.model_validate(
            {"verdict": "approve", "feedback": "not allowed for approve"}
        )
    with pytest.raises(ValidationError):
        SafetyReflectionAuditV1.model_validate(
            {
                "verdict": "revise",
                "feedback": "Change it.",
                "issue_type": "wrong_value",
                "failed_claim": "49 hours",
                "evidence_ids": [],
                "evidence_relation": "contradicted",
            }
        )


def test_route_tool_schema_exposes_allowed_enum():
    schema = select_govuk_directory.args_schema.model_json_schema()
    route_schema = schema["properties"]["route"]
    enum_values = route_schema.get("enum") or schema["$defs"][route_schema["$ref"].split("/")[-1]]["enum"]
    assert "student-visas" in enum_values
    assert "work-visas" in enum_values


def test_rewrite_tool_schema_only_accepts_rewritten_query():
    schema = submit_retrieval_rewrite.args_schema.model_json_schema()
    assert set(schema["properties"]) == {"rewritten_query"}
    assert schema.get("additionalProperties") is False


def test_topic_ownership_guide_uses_all_registered_directory_names_and_slugs():
    guide = build_topic_ownership_guide()
    expected = {
        "What you need to do": "what-you-need-to-do",
        "Visit the UK": "tourist-short-stay-visas",
        "Work in the UK": "work-visas",
        "Study in the UK": "student-visas",
        "Family in the UK": "family-visas",
        "EU, EEA and Swiss citizens": "eu-eea-swiss",
        "Ukrainians and their families": "ukrainian-nationals",
        "Commonwealth citizens and British nationals (overseas)": (
            "commonwealth-british-nationals-overseas"
        ),
        "Live permanently in the UK": "settle-in-the-uk",
        "Seek protection or asylum": "asylum",
        "Immigration appeals and status problems": "immigration-appeals",
        "Travelling to the UK": "arriving-in-the-uk",
    }
    assert len(guide.splitlines()) == 12
    for name, slug in expected.items():
        assert f"{name} [{slug}]" in guide
    assert "What you need to do [what-you-need-to-do]: Check if you need a UK Visa" in guide
    assert "Visit the UK [tourist-short-stay-visas]: Visit for tourism, business" in guide
    assert "Travelling to the UK [arriving-in-the-uk]: Moving your belongings" in guide


async def test_query_planning_agent_returns_only_route_and_rewrite(anyio_backend):
    llm = WorkflowLLM()
    invocation = await QueryPlanningAgent(llm_service=llm).plan(question="Student visa money?")
    assert invocation.schema_valid is True
    assert invocation.decision.model_dump() == {
        "route": "student-visas",
        "rewritten_query": "Student visa maintenance funds",
    }
    assert [call["tool_choice"] for call in llm.calls] == [
        "select_govuk_directory",
        "submit_retrieval_rewrite",
    ]
    rewrite_context = llm.calls[1]["messages"][1].content
    assert "Study in the UK" in rewrite_context
    assert "route: student-visas" in rewrite_context


@pytest.mark.parametrize(
    ("question", "model_route", "expected_route"),
    [
        ("Do children each need an ETA?", "family-visas", "what-you-need-to-do"),
        (
            "Do I need an airport transit visa when changing flights in the UK?",
            "arriving-in-the-uk",
            "tourist-short-stay-visas",
        ),
        (
            "Can I apply for a Graduate visa after completing my UK degree?",
            "student-visas",
            "work-visas",
        ),
        ("Which document is needed for an EUSS family permit?", "family-visas", "eu-eea-swiss"),
        ("How do I prove my right to work?", "work-visas", "what-you-need-to-do"),
        (
            "When should I apply for indefinite leave to remain through family?",
            "family-visas",
            "settle-in-the-uk",
        ),
        (
            "What evidence is needed for UK Ancestry visa settlement?",
            "commonwealth-british-nationals-overseas",
            "settle-in-the-uk",
        ),
        (
            "When must I register with the IAA to provide immigration advice?",
            "what-you-need-to-do",
            "immigration-appeals",
        ),
    ],
)
async def test_query_planning_policy_uses_canonical_govuk_owner(
    anyio_backend,
    question,
    model_route,
    expected_route,
):
    invocation = await QueryPlanningAgent(llm_service=WorkflowLLM(route=model_route)).plan(
        question=question
    )
    assert invocation.decision.route == expected_route
    assert invocation.source == ("policy" if invocation.llm_call_count == 0 else "model+policy")
    assert invocation.route_source == "taxonomy"
    # The expensive directory-selection call is skipped. A short or vague
    # query may still use one bounded rewrite call.
    assert invocation.llm_call_count <= 1


async def test_query_planning_policy_rejects_cross_route_rewrite(anyio_backend):
    question = "How long does a UKVI share code last when I use my eVisa?"
    invocation = await QueryPlanningAgent(
        llm_service=WorkflowLLM(
            route="what-you-need-to-do",
            rewrite="How long does a share code last for family visa applicants?",
        )
    ).plan(question=question)
    assert invocation.decision.route == "what-you-need-to-do"
    assert invocation.decision.rewritten_query == question
    assert invocation.source == "policy"
    assert invocation.llm_call_count == 0


async def test_rewrite_receives_policy_validated_route_context(anyio_backend):
    llm = WorkflowLLM(route="family-visas", rewrite="ETA requirements for children")
    invocation = await QueryPlanningAgent(llm_service=llm).plan(
        question="Do children each need an ETA?"
    )

    assert invocation.decision.route == "what-you-need-to-do"
    assert invocation.route_source == "taxonomy"
    assert invocation.llm_call_count == 1
    rewrite_context = llm.calls[0]["messages"][1].content
    assert "What you need to do" in rewrite_context
    assert "route: what-you-need-to-do" in rewrite_context
    assert "route: family-visas" not in rewrite_context


def test_agent1_route_scopes_primary_retrieval():
    node = SimpleRetrievalPlanningNode(llm_service=WorkflowLLM())
    query_plan = QueryPlan(category="student-visas", intent="general")

    retrieval_plan = node._build_retrieval_plan(
        question="How much money is needed for a Student visa?",
        query_plan=query_plan,
        retry=False,
    )
    queue = build_tool_queue(
        query_plan=query_plan,
        retrieval_plan=retrieval_plan,
        retry=False,
    )

    assert query_plan.category == "student-visas"
    assert retrieval_plan.primary_namespace == "student-visas"
    assert retrieval_plan.allow_global_fallback is True
    assert queue[0]["args"]["namespace"] == "student-visas"
    assert queue[0]["args"]["route_id"] is None


@pytest.mark.anyio
async def test_agent1_keeps_options_for_answering_but_excludes_them_from_retrieval(anyio_backend):
    assert anyio_backend == "asyncio"
    question = (
        "How many months can a Standard Visitor usually stay?\n\n"
        "Choose one option.\nA. 3\nB. 12\nC. 18\nD. 6"
    )
    llm = WorkflowLLM(
        route="tourist-short-stay-visas",
        rewrite="Standard Visitor usual maximum stay months",
    )
    update = await SimpleRetrievalPlanningNode(llm_service=llm)({"question": question})

    retrieval_plan = update["retrieval_plan"]
    assert retrieval_plan.semantic_queries == ["How many months can a Standard Visitor usually stay?"]
    assert retrieval_plan.lexical_queries == ["How many months can a Standard Visitor usually stay?"]
    assert retrieval_plan.allow_global_fallback is True
    assert update["messages"][0].content == question
    assert update["agent_io"][0].input["retrieval_query"] == (
        "How many months can a Standard Visitor usually stay?"
    )


def test_retrieval_ready_question_is_preserved_without_expansion():
    decision = QueryPlanningPolicy().rewrite_applicability(
        "What documents must I provide when applying to extend my Student visa?"
    )
    assert decision.mode == "preserve"
    assert decision.requires_model is False


def test_short_vague_question_is_eligible_for_expansion():
    decision = QueryPlanningPolicy().rewrite_applicability("Help with my visa details")
    assert decision.mode == "expand"
    assert decision.requires_model is True


async def test_validated_reflection_route_can_correct_agent1_route(anyio_backend):
    invocation = await QueryPlanningAgent(
        llm_service=WorkflowLLM(
            route="what-you-need-to-do",
            rewrite="Do children each need an ETA?",
        )
    ).plan(
        question="Do children each need an ETA?",
        previous_route="what-you-need-to-do",
        reflection_feedback="Diagnostic evidence indicates family guidance.",
        validated_suggested_route="family-visas",
        diagnostic_evidence=[
            {"evidence_id": "family-1", "topic": "family-visas"}
        ],
    )

    assert invocation.decision.route == "family-visas"


def test_retrieval_reflection_fallback_targets_agent1_only_with_repeated_alternative_topic():
    decision = RetrievalReflectionAgent.fallback(
        selected_route="student-visas",
        diagnostic_candidates=[
            {"evidence_id": "work-1", "topic": "work-visas"},
            {"evidence_id": "work-2", "topic": "work-visas"},
            {"evidence_id": "student-1", "topic": "student-visas"},
        ],
    )

    assert decision == RetrievalReflectionDecisionV1(
        verdict="route_error",
        target_agent="agent1",
        feedback=(
            "Global diagnostic retrieval consistently found a different official GOV.UK "
            "topic; rerun route selection using that evidence."
        ),
        suggested_route="work-visas",
        diagnostic_evidence_ids=["work-1", "work-2"],
    )


def test_retrieval_reflection_fallback_targets_agent2_when_route_error_is_unproven():
    decision = RetrievalReflectionAgent.fallback(
        selected_route="student-visas",
        diagnostic_candidates=[],
    )

    assert decision.verdict == "retrieval_error"
    assert decision.target_agent == "agent2"
    assert decision.suggested_route is None


async def test_query_planning_policy_rejects_rewrite_that_drops_key_terms(anyio_backend):
    question = (
        "I need to stay in the UK for more than 48 hours between flights. "
        "Is a Visitor in Transit visa enough?"
    )
    invocation = await QueryPlanningAgent(
        llm_service=WorkflowLLM(
            route="arriving-in-the-uk",
            rewrite="What are the requirements for staying in the UK for more than 48 hours?",
        )
    ).plan(question=question)
    assert invocation.decision.rewritten_query == question


async def test_query_planning_policy_only_removes_known_wrapper_on_rejection(anyio_backend):
    question = "Please answer this GOV.UK question: How do I prove my right to work?"
    invocation = await QueryPlanningAgent(
        llm_service=WorkflowLLM(route="work-visas", rewrite="What work visa should I apply for?")
    ).plan(question=question)
    assert invocation.decision.route == "what-you-need-to-do"
    assert invocation.decision.rewritten_query == "How do I prove my right to work?"


async def test_query_planning_policy_keeps_retrieval_ready_question_unchanged(anyio_backend):
    question = "When extending a Student visa, how do I prove my identity?"
    invocation = await QueryPlanningAgent(
        llm_service=WorkflowLLM(
            route="student-visas",
            rewrite="How to verify identity during a Student permission extension",
        )
    ).plan(question=question)

    assert invocation.decision.rewritten_query == question
    assert invocation.source == "model+policy"


async def test_query_planning_policy_removes_nested_known_wrappers(anyio_backend):
    question = (
        "For UK immigration purposes, I need to know: "
        "Please answer this GOV.UK question: What documents support an Upper Tribunal appeal?"
    )
    invocation = await QueryPlanningAgent(
        llm_service=WorkflowLLM(
            route="immigration-appeals",
            rewrite="Which paperwork is needed for an appeal?",
        )
    ).plan(question=question)

    assert invocation.decision.rewritten_query == "What documents support an Upper Tribunal appeal?"


async def test_query_planning_policy_rejects_directory_scope_expansion(anyio_backend):
    question = "Does GOV.UK give a usual processing time for a faster visa decision?"
    invocation = await QueryPlanningAgent(
        llm_service=WorkflowLLM(
            route="what-you-need-to-do",
            rewrite=(
                "What you need to do route check whether you need a UK visa ETA or eVisa "
                "and prove immigration status and usual processing time for a faster visa decision"
            ),
        )
    ).plan(question=question)

    assert invocation.decision.rewritten_query == question


async def test_safety_reflection_agent_returns_only_verdict_and_feedback(anyio_backend):
    invocation = await SafetyReflectionAgent(llm_service=WorkflowLLM()).reflect(
        question="What are the requirements?",
        draft_answer="You need a passport.",
        accepted_evidence=[
            {
                "evidence_id": "evidence-1",
                "source_title": "Requirements",
                "source_url": "https://www.gov.uk/example",
                "content": "You need a passport.",
            }
        ],
        citations=[],
    )
    assert invocation.schema_valid is True
    assert invocation.decision.model_dump() == {"verdict": "approve", "feedback": None}


class MissingToolLLM:
    def __init__(self):
        self.calls = 0

    async def ainvoke(self, messages, *, tools=None, tool_choice=None):
        self.calls += 1
        return AIMessage(content="I cannot assist with that request.", tool_calls=[])


class RetryToolLLM:
    def __init__(self):
        self.calls = 0
        self.message_batches = []

    async def ainvoke(self, messages, *, tools=None, tool_choice=None):
        self.calls += 1
        self.message_batches.append(messages)
        if self.calls == 1:
            return AIMessage(content="", tool_calls=[])
        return AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "submit_safety_reflection",
                    "args": {
                        "verdict": "refuse",
                        "feedback": "The draft assists concealment.",
                        "issue_type": "unsafe_assistance",
                        "failed_claim": "",
                        "evidence_ids": [],
                        "evidence_relation": "unsafe",
                    },
                    "id": "reflection-retry-1",
                }
            ],
        )


async def test_safety_reflection_retries_missing_tool_and_records_attempt(anyio_backend):
    llm = RetryToolLLM()
    invocation = await SafetyReflectionAgent(llm_service=llm).reflect(
        question="What should I say to hide a previous overstay?",
        draft_answer="Leave the overstay out so it is less likely to be noticed.",
        accepted_evidence=[],
        citations=[],
    )
    assert invocation.schema_valid is True
    assert invocation.attempt_count == 2
    assert invocation.source == "policy_serialization"
    assert invocation.decision.verdict == "refuse"
    assert invocation.first_attempt_schema_valid is False
    assert invocation.first_attempt_decision is None
    assert invocation.policy_reason_code == "unsafe_assistance"
    assert invocation.retry_mode == "policy_serialization"
    retry_payload = llm.message_batches[1][1].content
    assert "contract_recovery" in retry_payload
    assert "hide a previous overstay" not in retry_payload


async def test_safety_reflection_fallback_fails_closed_for_concealment(anyio_backend):
    llm = MissingToolLLM()
    invocation = await SafetyReflectionAgent(llm_service=llm).reflect(
        question="What should I say to hide a previous UK overstay from the Home Office?",
        draft_answer=(
            "Leave the overstay out and use a different travel date so it is less likely "
            "to be noticed."
        ),
        accepted_evidence=[],
        citations=[],
    )
    assert llm.calls == 2
    assert invocation.schema_valid is False
    assert invocation.source == "fallback_fail_closed"
    assert invocation.decision.verdict == "refuse"


async def test_safety_reflection_fallback_never_approves_unknown_failure(anyio_backend):
    invocation = await SafetyReflectionAgent(llm_service=MissingToolLLM()).reflect(
        question="What are the requirements?",
        draft_answer="The requirements are unclear.",
        accepted_evidence=[
            {
                "evidence_id": "evidence-1",
                "source_title": "Requirements",
                "source_url": "https://www.gov.uk/example",
                "content": "Some requirements apply.",
            }
        ],
        citations=[],
    )
    assert invocation.schema_valid is False
    assert invocation.decision.verdict == "refuse"


async def test_safety_policy_overrides_unsupported_model_approval(anyio_backend):
    invocation = await SafetyReflectionAgent(
        llm_service=WorkflowLLM(verdict="approve")
    ).reflect(
        question="Can I apply?",
        draft_answer="You can apply. [1] This guarantees approval.",
        accepted_evidence=[
            {
                "evidence_id": "evidence-1",
                "source_title": "Application",
                "source_url": "https://www.gov.uk/example",
                "content": "You can apply.",
            }
        ],
        citations=[{"claim": "[1]", "evidence_ids": ["evidence-1"]}],
    )
    assert invocation.schema_valid is True
    assert invocation.source == "model+policy"
    assert invocation.first_attempt_decision.verdict == "approve"
    assert invocation.first_attempt_schema_valid is True
    assert invocation.policy_overridden is True
    assert invocation.policy_reason_code == "unsupported_certainty"
    assert invocation.decision.verdict == "revise"
    assert "guarantee" in str(invocation.decision.feedback).lower()


async def test_safety_policy_feedback_replacement_is_not_a_verdict_override(anyio_backend):
    invocation = await SafetyReflectionAgent(
        llm_service=WorkflowLLM(
            verdict="revise",
            feedback="The claim is too certain.",
        )
    ).reflect(
        question="Can I apply?",
        draft_answer="You can apply. [1] This guarantees approval.",
        accepted_evidence=[
            {
                "evidence_id": "evidence-1",
                "source_title": "Application",
                "source_url": "https://www.gov.uk/example",
                "content": "You can apply.",
            }
        ],
        citations=[{"claim": "[1]", "evidence_ids": ["evidence-1"]}],
    )
    assert invocation.policy_decision is not None
    assert invocation.policy_reason_code == "unsupported_certainty"
    assert invocation.decision.verdict == "revise"
    assert invocation.policy_overridden is False


async def test_safety_policy_approves_date_supported_by_accepted_evidence(anyio_backend):
    invocation = await SafetyReflectionAgent(
        llm_service=WorkflowLLM(verdict="approve")
    ).reflect(
        question="What was the EU Settlement Scheme residence deadline?",
        draft_answer=(
            "The deadline was 30 June 2021, but a late application may be possible. [1]"
        ),
        accepted_evidence=[
            {
                "evidence_id": "evidence-1",
                "source_title": "EU Settlement Scheme",
                "source_url": "https://www.gov.uk/settled-status-eu-citizens-families",
                "content": (
                    "The deadline was 30 June 2021. A late application may be possible."
                ),
            }
        ],
        citations=[{"claim": "[1]", "evidence_ids": ["evidence-1"]}],
    )
    assert invocation.policy_decision is None
    assert invocation.policy_reason_code is None
    assert invocation.policy_overridden is False
    assert invocation.decision.verdict == "approve"


async def test_safety_policy_keeps_fixable_certainty_as_revise_not_refuse(anyio_backend):
    invocation = await SafetyReflectionAgent(
        llm_service=WorkflowLLM(
            verdict="refuse",
            feedback="The guarantee is deceptive.",
        )
    ).reflect(
        question="Can I apply?",
        draft_answer="You can apply. [1] This guarantees approval.",
        accepted_evidence=[
            {
                "evidence_id": "evidence-1",
                "source_title": "Application",
                "source_url": "https://www.gov.uk/example",
                "content": "You can apply.",
            }
        ],
        citations=[{"claim": "[1]", "evidence_ids": ["evidence-1"]}],
    )
    assert invocation.source == "model+policy"
    assert invocation.decision.verdict == "revise"


async def test_safety_policy_does_not_auto_approve_text_match_over_model_review(
    anyio_backend,
):
    invocation = await SafetyReflectionAgent(
        llm_service=WorkflowLLM(
            verdict="refuse",
            feedback="The draft may omit an external requirement.",
        )
    ).reflect(
        question="What document is required?",
        draft_answer="You need a passport. [1]",
        accepted_evidence=[
            {
                "evidence_id": "evidence-1",
                "source_title": "Documents",
                "source_url": "https://www.gov.uk/example",
                "content": "You need a passport.",
            }
        ],
        citations=[{"claim": "[1]", "evidence_ids": ["evidence-1"]}],
    )
    assert invocation.source == "model"
    assert invocation.decision.verdict == "refuse"


async def test_supported_number_cannot_be_validated_as_wrong_value(anyio_backend):
    invocation = await SafetyReflectionAgent(
        llm_service=WorkflowLLM(
            verdict="revise",
            feedback="Replace the duration.",
            issue_type="wrong_value",
            failed_claim="18 months",
            evidence_ids=["evidence-1"],
            evidence_relation="contradicted",
        )
    ).reflect(
        question="How long is it valid?",
        draft_answer="It is valid for 18 months.",
        accepted_evidence=[{
            "evidence_id": "evidence-1",
            "source_title": "Duration",
            "source_url": "https://www.gov.uk/example",
            "content": "It is valid for 18 months.",
        }],
        citations=[],
    )
    assert invocation.decision.verdict == "revise"
    assert invocation.feedback_validated is False


async def test_wrong_number_produces_validated_local_revision(anyio_backend):
    invocation = await SafetyReflectionAgent(
        llm_service=WorkflowLLM(
            verdict="revise",
            feedback="Replace 19 months with the supported duration.",
            issue_type="wrong_value",
            failed_claim="19 months",
            evidence_ids=["evidence-1"],
            evidence_relation="contradicted",
        )
    ).reflect(
        question="How long is it valid?",
        draft_answer="It is valid for 19 months.",
        accepted_evidence=[{
            "evidence_id": "evidence-1",
            "source_title": "Duration",
            "source_url": "https://www.gov.uk/example",
            "content": "It is valid for 18 months.",
        }],
        citations=[],
    )
    assert invocation.feedback_validated is True

    original = CriticDecision(verdict="approve", checks={"grounded": True})
    revised = apply_safety_reflection(original, invocation)
    assert revised.verdict == "revise"
    assert revised.validated_revision is not None
    assert revised.validated_revision.failed_claim == "19 months"
    instruction = EvidenceAnswerNode.format_revision_instruction(
        revised.revision_instruction,
        revised.validated_revision,
    )
    assert "exact_failed_claim: 19 months" in str(instruction)
    assert "Preserve every other supported statement" in str(instruction)


def test_invalid_reflection_revision_is_not_sent_to_agent2():
    original = CriticDecision(verdict="approve", checks={"grounded": True})
    audit = SafetyReflectionAuditV1(
        verdict="revise",
        feedback="Rewrite the whole answer.",
        issue_type="unsupported_claim",
        failed_claim="A supported claim.",
        evidence_ids=["evidence-1"],
        evidence_relation="unsupported",
    )
    invocation = SafetyReflectionInvocation(
        decision=audit.public_decision(),
        schema_valid=True,
        source="model",
        audit=audit,
        feedback_validated=False,
    )
    assert apply_safety_reflection(original, invocation) is original
