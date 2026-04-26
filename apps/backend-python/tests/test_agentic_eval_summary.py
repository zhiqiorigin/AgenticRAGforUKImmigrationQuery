import pytest

from app.evaluation.run_agentic_rag_eval import build_turn_case, run_single_case, summarize
from app.schemas.chat import AgentState, RAGQueryResponse


@pytest.fixture
def anyio_backend():
    return "asyncio"


def test_summarize_reports_check_accuracies_and_wrong_fee_rate():
    results = [
        {
            "mode": "agentic",
            "latency_ms": 100,
            "citation_count": 1,
            "tags": ["family", "fees"],
            "agent_state": {"needs_clarification": False},
            "error": None,
            "passed": True,
            "checks": {
                "category": {"passed": True},
                "selected_tool": {"passed": True},
                "matched_rule_id": {"passed": True},
                "answer_contains": {"passed": True},
                "citation_url": {"passed": True},
            },
        },
        {
            "mode": "agentic",
            "latency_ms": 200,
            "citation_count": 0,
            "tags": ["family", "fees"],
            "agent_state": {"needs_clarification": False},
            "error": None,
            "passed": False,
            "checks": {
                "category": {"passed": True},
                "selected_tool": {"passed": True},
                "matched_rule_id": {"passed": False},
                "answer_contains": {"passed": False},
                "citation_url": {"passed": False},
            },
        },
    ]

    summary = summarize(results)
    agentic = summary["by_mode"]["agentic"]

    assert agentic["category_accuracy"] == {
        "passed": 2,
        "total": 2,
        "accuracy": 1.0,
    }
    assert agentic["tool_selection_accuracy"] == {
        "passed": 2,
        "total": 2,
        "accuracy": 1.0,
    }
    assert agentic["rule_match_accuracy"] == {
        "passed": 1,
        "total": 2,
        "accuracy": 0.5,
    }
    assert agentic["wrong_fee_cases"] == 1
    assert agentic["fee_answer_cases"] == 2
    assert agentic["wrong_fee_rate"] == 0.5


def test_summarize_reports_multi_turn_metrics():
    results = [
        {
            "mode": "agentic",
            "latency_ms": 150,
            "citation_count": 1,
            "turn_count": 2,
            "tags": ["family", "fees", "multi-turn"],
            "agent_state": {"needs_clarification": False},
            "error": None,
            "passed": True,
            "checks": {
                "turn_count": {"passed": True},
                "turn_sequence": {"passed": True},
            },
        },
        {
            "mode": "agentic",
            "latency_ms": 100,
            "citation_count": 0,
            "turn_count": 1,
            "tags": ["student"],
            "agent_state": {"needs_clarification": True},
            "error": None,
            "passed": True,
            "checks": {},
        },
    ]

    summary = summarize(results)
    agentic = summary["by_mode"]["agentic"]

    assert agentic["multi_turn_cases"] == 1
    assert agentic["avg_turn_count"] == 1.5
    assert agentic["turn_count_accuracy"] == {
        "passed": 1,
        "total": 1,
        "accuracy": 1.0,
    }
    assert agentic["turn_sequence_accuracy"] == {
        "passed": 1,
        "total": 1,
        "accuracy": 1.0,
    }


def test_build_turn_case_does_not_inherit_final_turn_expectations():
    case = {
        "id": "multi_turn",
        "tags": ["multi-turn"],
        "expected_category": "family-visas",
        "expected_selected_tool": "fee_rule",
    }
    turn = {
        "question": "How much does a family visa cost?",
        "expected_selected_tool": "clarification",
    }

    turn_case = build_turn_case(case, turn, 1)

    assert turn_case["id"] == "multi_turn_turn_1"
    assert turn_case["expected_category"] == "family-visas"
    assert turn_case["expected_selected_tool"] == "clarification"


@pytest.mark.anyio
async def test_run_single_case_records_each_turn(anyio_backend):
    assert anyio_backend == "asyncio"

    class FakeAgentService:
        async def query(self, **kwargs):
            if kwargs["conversation_id"]:
                return RAGQueryResponse(
                    question=kwargs["question"],
                    answer="The fee is GBP 2,064.",
                    citations=[],
                    retrieval_count=1,
                    conversation_id=kwargs["conversation_id"],
                    agent_state=AgentState(
                        mode="agentic",
                        needs_clarification=False,
                        intent="fees",
                        selected_categories=["family-visas"],
                        selected_namespace="family-visas",
                        selected_tool="fee_rule",
                        matched_rule_id="family_partner_parent_child_outside_uk",
                        extracted_facts={
                            "relationship": "spouse",
                            "application_location": "outside_uk",
                        },
                    ),
                )
            return RAGQueryResponse(
                question=kwargs["question"],
                answer="I need a little more information before I can answer this reliably.",
                citations=[],
                retrieval_count=0,
                conversation_id="conversation-1",
                agent_state=AgentState(
                    mode="agentic",
                    needs_clarification=True,
                    intent="fees",
                    selected_categories=["family-visas"],
                    selected_namespace="family-visas",
                    selected_tool="clarification",
                    missing_facts=[
                        "What is your relationship to the person you want to join in the UK?",
                        "Are you applying from inside or outside the UK?",
                    ],
                ),
            )

    case = {
        "id": "family_fee_multiturn",
        "tags": ["family", "fees", "multi-turn"],
        "expected_turn_count": 2,
        "expected_selected_tool": "fee_rule",
        "expected_matched_rule_id": "family_partner_parent_child_outside_uk",
        "turns": [
            {
                "question": "How much does a family visa cost?",
                "expected_selected_tool": "clarification",
                "expected_needs_clarification": True,
            },
            {
                "question": "I am a spouse applying from outside the UK.",
                "expected_selected_tool": "fee_rule",
                "expected_needs_clarification": False,
            },
        ],
    }

    result = await run_single_case(
        db=object(),
        case=case,
        mode="agentic",
        rag_service=None,
        agent_service=FakeAgentService(),
        top_k=5,
        knowledge_base_id=None,
        rag_category_mode="none",
    )

    assert result["turn_count"] == 2
    assert result["conversation_id"] == "conversation-1"
    assert result["turns"][0]["agent_state"]["selected_tool"] == "clarification"
    assert result["turns"][1]["agent_state"]["selected_tool"] == "fee_rule"
    assert result["checks"]["turn_count"]["passed"] is True
    assert result["checks"]["turn_sequence"]["passed"] is True
