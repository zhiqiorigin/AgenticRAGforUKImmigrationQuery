import pytest

from app.core.rules.fee_rule_service import FeeRuleService
from app.core.agent.service import AgentService
from app.core.memory.conversation_memory import ConversationMemory
from app.models.conversation import Conversation
from app.models.message import Message


@pytest.fixture
def anyio_backend():
    return "asyncio"


def test_fee_rule_service_matches_family_spouse_outside_uk():
    match = FeeRuleService().match(
        category="family-visas",
        intent="fees",
        facts={
            "relationship": "spouse",
            "application_location": "outside_uk",
        },
    )

    assert match is not None
    assert match.rule.id == "family_partner_parent_child_outside_uk"
    assert match.rule.amount == "GBP 2,064"
    assert "spouse" in match.answer
    assert "GBP 2,064" in match.answer
    assert "Route to Settlement" in match.answer
    assert "partner, parent or child" in match.answer
    assert "home-office-immigration-and-nationality-fees-8-april-2026" in match.citation.url


def test_fee_rule_service_matches_family_partner_inside_uk():
    match = FeeRuleService().match(
        category="family-visas",
        intent="fees",
        facts={
            "relationship": "partner",
            "application_location": "inside_uk",
        },
    )

    assert match is not None
    assert match.rule.id == "family_partner_parent_child_inside_uk"
    assert match.rule.amount == "GBP 1,407"
    assert "partner" in match.answer
    assert "GBP 1,407" in match.answer


def test_fee_rule_service_matches_standard_visitor_fee():
    match = FeeRuleService().match(
        category="tourist-short-stay-visas",
        intent="fees",
        facts={},
    )

    assert match is not None
    assert match.rule.id == "standard_visitor_6_month_fee"
    assert match.rule.amount == "GBP 135"
    assert "Standard Visitor visa" in match.answer
    assert "GBP 135" in match.answer


def test_fee_rule_service_matches_student_fee():
    match = FeeRuleService().match(
        category="student-visas",
        intent="fees",
        facts={},
    )

    assert match is not None
    assert match.rule.id == "student_visa_application_fee"
    assert match.rule.amount == "GBP 558"
    assert "Student visa" in match.answer
    assert "GBP 558" in match.answer


RELATIONSHIP_QUESTION = "What is your relationship to the person you want to join in the UK?"
LOCATION_QUESTION = "Are you applying from inside or outside the UK?"


class FakeDb:
    def __init__(self):
        self.added = []
        self.flushed = False

    def add(self, obj):
        self.added.append(obj)

    def flush(self):
        self.flushed = True
        for obj in self.added:
            if isinstance(obj, Conversation) and obj.id is None:
                obj.id = "conversation-1"


@pytest.mark.anyio
async def test_agent_service_returns_deterministic_fee_rule_answer_for_supported_question(anyio_backend):
    assert anyio_backend == "asyncio"
    response = await AgentService().query(
        db=None,
        question="I want to join my spouse from outside the UK. How much does a family visa cost?",
        top_k=5,
    )

    assert response.answer.startswith("The current GOV.UK application fee")
    assert response.retrieval_count == 1
    assert "home-office-immigration-and-nationality-fees-8-april-2026" in response.citations[0].url
    assert response.agent_state.selected_tool == "fee_rule"
    assert response.agent_state.matched_rule_id == "family_partner_parent_child_outside_uk"
    assert response.agent_state.reflection_verdict == "approve"
    assert response.agent_state.reflection_checks["rule_exact"] is True
    assert response.agent_state.evidence_sufficiency == "sufficient"
    assert response.agent_state.next_action == "return"
    assert response.agent_state.extracted_facts == {
        "application_location": "outside_uk",
        "relationship": "spouse",
    }


@pytest.mark.anyio
async def test_agent_service_returns_deterministic_fee_rule_answer_for_visitor_fee(anyio_backend):
    assert anyio_backend == "asyncio"
    response = await AgentService().query(
        db=None,
        question="How much does a Standard Visitor visa cost?",
        top_k=5,
    )

    assert response.agent_state.selected_categories == ["tourist-short-stay-visas"]
    assert response.agent_state.selected_tool == "fee_rule"
    assert response.agent_state.matched_rule_id == "standard_visitor_6_month_fee"
    assert response.agent_state.verification_status == "approved"
    assert response.agent_state.reflection_verdict == "approve"
    assert "GBP 135" in response.answer


@pytest.mark.anyio
async def test_agent_service_returns_deterministic_fee_rule_answer_for_student_fee(anyio_backend):
    assert anyio_backend == "asyncio"
    response = await AgentService().query(
        db=None,
        question="How much does a Student visa cost?",
        top_k=5,
    )

    assert response.agent_state.selected_categories == ["student-visas"]
    assert response.agent_state.selected_tool == "fee_rule"
    assert response.agent_state.matched_rule_id == "student_visa_application_fee"
    assert response.agent_state.verification_status == "approved"
    assert "GBP 558" in response.answer


@pytest.mark.anyio
async def test_agent_service_persists_agentic_turn_with_conversation_id(anyio_backend):
    assert anyio_backend == "asyncio"
    db = FakeDb()

    response = await AgentService().query(
        db=db,
        question="How much does a family visa cost?",
        top_k=5,
    )

    assistant_message = next(obj for obj in db.added if isinstance(obj, Message) and obj.role == "assistant")
    assert db.flushed is True
    assert response.conversation_id == "conversation-1"
    assert assistant_message.agent_state["selected_tool"] == "clarification"
    assert assistant_message.agent_state["extracted_facts"] == {}
    assert assistant_message.agent_state["asked_missing_facts"] == [RELATIONSHIP_QUESTION]
    assert assistant_message.agent_state["asked_missing_fact_keys"] == ["relationship"]


@pytest.mark.anyio
async def test_agent_service_uses_known_facts_for_multi_turn_fee_answer(anyio_backend):
    assert anyio_backend == "asyncio"
    response = await AgentService().query(
        db=None,
        question="I am applying from outside the UK.",
        top_k=5,
        category="family-visas",
        known_facts={"relationship": "spouse"},
        prior_intent="fees",
    )

    assert response.agent_state.selected_tool == "fee_rule"
    assert response.agent_state.needs_clarification is False
    assert response.agent_state.extracted_facts == {
        "relationship": "spouse",
        "application_location": "outside_uk",
    }


@pytest.mark.anyio
async def test_agent_service_prefers_current_question_category_over_conversation_memory(anyio_backend):
    assert anyio_backend == "asyncio"

    class MemoryService:
        def load(self, db, conversation_id):
            return ConversationMemory(
                conversation=Conversation(id="conversation-1", visa_category="family-visas"),
                category="family-visas",
                prior_intent="fees",
                known_facts={"relationship": "spouse"},
                asked_missing_facts=[RELATIONSHIP_QUESTION],
            )

        def persist(self, db, memory, response):
            response.conversation_id = str(memory.conversation.id)

    response = await AgentService(conversation_memory_service=MemoryService()).query(
        db=object(),
        conversation_id="conversation-1",
        question="Can I apply for a Student visa?",
        top_k=5,
    )

    assert response.agent_state.selected_categories == ["student-visas"]
    assert response.agent_state.intent == "eligibility"
    assert response.agent_state.extracted_facts == {}
    assert response.agent_state.next_question == "Have you received a CAS from a licensed student sponsor?"


@pytest.mark.anyio
async def test_agent_service_uses_persisted_conversation_memory_for_next_turn(anyio_backend):
    assert anyio_backend == "asyncio"

    class MemoryService:
        def load(self, db, conversation_id):
            return ConversationMemory(
                conversation=Conversation(id="conversation-1", visa_category="family-visas"),
                category="family-visas",
                prior_intent="fees",
                known_facts={"relationship": "spouse"},
            )

        def persist(self, db, memory, response):
            response.conversation_id = str(memory.conversation.id)

    response = await AgentService(conversation_memory_service=MemoryService()).query(
        db=object(),
        conversation_id="conversation-1",
        question="I am applying from outside the UK.",
        top_k=5,
    )

    assert response.conversation_id == "conversation-1"
    assert response.agent_state.selected_tool == "fee_rule"
    assert response.agent_state.extracted_facts == {
        "relationship": "spouse",
        "application_location": "outside_uk",
    }


@pytest.mark.anyio
async def test_agent_service_asks_unasked_missing_fact_before_repeating(anyio_backend):
    assert anyio_backend == "asyncio"

    class MemoryService:
        def load(self, db, conversation_id):
            return ConversationMemory(
                conversation=Conversation(id="conversation-1", visa_category="family-visas"),
                category="family-visas",
                prior_intent="fees",
                known_facts={},
                asked_missing_facts=[RELATIONSHIP_QUESTION],
                asked_missing_fact_keys=["relationship"],
            )

        def persist(self, db, memory, response):
            response.conversation_id = str(memory.conversation.id)

    response = await AgentService(conversation_memory_service=MemoryService()).query(
        db=object(),
        conversation_id="conversation-1",
        question="I am not sure yet.",
        top_k=5,
    )

    assert response.agent_state.selected_tool == "clarification"
    assert response.agent_state.next_question == LOCATION_QUESTION
    assert response.agent_state.asked_missing_facts == [
        RELATIONSHIP_QUESTION,
        LOCATION_QUESTION,
    ]
    assert response.agent_state.asked_missing_fact_keys == [
        "relationship",
        "application_location",
    ]


@pytest.mark.anyio
async def test_agent_service_persists_and_reloads_conversation_memory_with_db(db_session, anyio_backend):
    assert anyio_backend == "asyncio"
    service = AgentService()

    first_response = await service.query(
        db=db_session,
        question="How much does a family visa cost?",
        top_k=5,
    )

    assert first_response.conversation_id
    assert first_response.agent_state.selected_tool == "clarification"
    assert first_response.agent_state.asked_missing_facts == [RELATIONSHIP_QUESTION]
    assert first_response.agent_state.asked_missing_fact_keys == ["relationship"]

    second_response = await service.query(
        db=db_session,
        conversation_id=first_response.conversation_id,
        question="I am a spouse applying from outside the UK.",
        top_k=5,
    )

    messages = db_session.query(Message).filter(Message.conversation_id == first_response.conversation_id).all()
    assert len(messages) == 4
    assert second_response.conversation_id == first_response.conversation_id
    assert second_response.agent_state.selected_tool == "fee_rule"
    assert second_response.agent_state.matched_rule_id == "family_partner_parent_child_outside_uk"
    assert second_response.agent_state.extracted_facts == {
        "relationship": "spouse",
        "application_location": "outside_uk",
    }
