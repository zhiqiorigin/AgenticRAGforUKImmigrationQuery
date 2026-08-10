from datetime import datetime, timedelta, timezone

import pytest

from app.core.agent_core.application_assistant import (
    ApplicationAssistantHandler,
)
from app.core.agent_core.context import ContextBuilder
from app.core.agent_core.contracts import AgentRoute, AgentRunRequest, RouteDecision
from app.core.agent_core.harness import AgentHarness, HarnessRunContext
from app.core.agent_core.router import ModelDomainRouteAgent
from app.core.agent_core.runtime.events import (
    AgentRunEventEmitter,
    bind_agent_event_emitter,
)
from app.core.agent_core.tools.application_context import (
    application_case_search_definition,
    application_change_propose_definition,
    application_context_read_definition,
)
from app.core.agent_core.tools.application_review import (
    application_template_resolve_definition,
    success_pattern_search_definition,
    template_compare_definition,
)
from app.core.agent_core.tools.catalog import build_tool_catalog


@pytest.fixture
def anyio_backend():
    return "asyncio"


def runtime_bundle():
    now = datetime.now(timezone.utc)
    return {
        "schemaVersion": "application-runtime.v1",
        "issuedAt": now.isoformat(),
        "expiresAt": (now + timedelta(minutes=5)).isoformat(),
        "total": 1,
        "hasMore": False,
        "selectionRequired": False,
        "boundCaseRef": None,
        "activeCaseRef": "case_ref_1",
        "portfolio": [
            {
                "caseRef": "case_ref_1",
                "title": "My Student visa application",
                "route": "Student visa",
                "stage": "preparing",
                "status": "active",
                "updatedAt": now.isoformat(),
            }
        ],
        "snapshotsByCaseRef": {
            "case_ref_1": {
                "caseRef": "case_ref_1",
                "applicationRevision": 4,
                "applicationVersion": 2,
                "templateId": "student-visa-application-flow",
                "templateVersion": 3,
                "title": "My Student visa application",
                "route": "Student visa",
                "stage": "preparing",
                "status": "active",
                "fields": [
                    {
                        "id": "nationality",
                        "section": "Identity",
                        "label": "Nationality",
                        "dataType": "country",
                        "required": True,
                        "visible": True,
                        "value": "China",
                    }
                ],
                "progress": [],
                "materials": [],
            }
        },
    }


def harness_and_runtime():
    harness = AgentHarness(
        build_tool_catalog(
            [
                application_case_search_definition(),
                application_context_read_definition(),
                application_change_propose_definition(),
                application_template_resolve_definition(),
                success_pattern_search_definition(),
                template_compare_definition(),
            ]
        )
    )
    runtime = HarnessRunContext(
        run_id="run-application-1",
        handler_id="application_assistant",
        db=object(),
        top_k=5,
        knowledge_base_id=None,
        category=None,
        user_id="user-1",
        application_context=runtime_bundle(),
        runtime_scopes={
            "tool:application_case_search",
            "tool:application_context_read",
            "tool:application_change_propose",
        },
    )
    return harness, runtime


class PlanningChat:
    provider = "test"
    model_name = "application-planner"

    def __init__(self, outputs: list[str]):
        self.outputs = list(outputs)
        self.prompts: list[str] = []

    async def generate(self, prompt: str, system_prompt: str | None = None):
        self.prompts.append(prompt)
        return self.outputs.pop(0)


@pytest.mark.anyio
async def test_application_tools_require_search_then_same_run_read_before_propose():
    harness, runtime = harness_and_runtime()

    before_search = await harness.execute(
        context=runtime,
        call_id="read-before-search",
        tool_name="application_context_read",
        arguments={"caseRef": "case_ref_1", "section": "fields"},
    )
    assert before_search.status == "failed"

    search = await harness.execute(
        context=runtime,
        call_id="search",
        tool_name="application_case_search",
        arguments={},
    )
    assert search.status == "succeeded"

    before_read = await harness.execute(
        context=runtime,
        call_id="propose-before-read",
        tool_name="application_change_propose",
        arguments={
            "caseRef": "case_ref_1",
            "changes": [
                {
                    "fieldId": "nationality",
                    "proposedValue": "France",
                    "reason": "Requested by the user.",
                }
            ],
        },
    )
    assert before_read.status == "failed"

    read = await harness.execute(
        context=runtime,
        call_id="read",
        tool_name="application_context_read",
        arguments={"caseRef": "case_ref_1", "section": "fields"},
    )
    assert read.status == "succeeded"
    assert read.output["readReceipt"]["runId"] == runtime.run_id

    proposal = await harness.execute(
        context=runtime,
        call_id="propose",
        tool_name="application_change_propose",
        arguments={
            "caseRef": "case_ref_1",
            "changes": [
                {
                    "fieldId": "nationality",
                    "proposedValue": "France",
                    "reason": "Requested by the user.",
                }
            ],
        },
    )
    assert proposal.status == "succeeded"
    draft = proposal.output["proposalDraft"]
    assert draft["baseApplicationRevision"] == 4
    assert draft["changes"][0]["currentValue"] == "China"


@pytest.mark.anyio
async def test_application_handler_inspects_without_proposal_and_changes_only_via_draft():
    harness, runtime = harness_and_runtime()
    handler = ApplicationAssistantHandler(
        harness,
        PlanningChat(
            [
                '{"mode":"inspect","inspect_focus":"fields","case_query":null,'
                '"reason_code":"inspect_saved_form",'
                '"public_reasoning_summary":"Review the saved fields to answer the question."}',
                '{"answer":"Nationality is saved as China."}',
            ]
        ),
    )
    route = RouteDecision(
        route=AgentRoute.WORKFLOW,
        handler_id="application_assistant",
        workflow_id="application",
        reason_code="application_assistance",
    )

    inspect_envelope = ContextBuilder().build(
        request=AgentRunRequest(question="Check my application form")
    )
    emitter = AgentRunEventEmitter(run_id=inspect_envelope.run_id)
    with bind_agent_event_emitter(emitter):
        inspected = await handler.run(
            envelope=inspect_envelope,
            route=route,
            runtime=runtime,
        )
    assert inspected.application_task_mode == "inspect"
    assert inspected.application_proposal_draft is None
    assert inspected.answer == "Nationality is saved as China."
    assert [call["tool"] for call in inspected.tool_calls] == [
        "application_case_search",
        "application_context_read",
    ]
    events = emitter.replay()
    assert any(
        event.type == "thinking.completed"
        and event.summary_kind == "action_reason"
        for event in events
    )
    assert any(
        event.type == "agent.status"
        and event.phase.value == "evaluating"
        for event in events
    )

    change_harness, change_runtime = harness_and_runtime()
    change_handler = ApplicationAssistantHandler(
        change_harness,
        PlanningChat(
            [
                '{"mode":"propose_change","inspect_focus":null,"case_query":null,'
                '"reason_code":"change_saved_value"}',
                '{"changes":[{"fieldId":"nationality","proposedValue":"法国",'
                '"reason":"按用户要求更新国籍","severity":"requires_confirmation"}]}',
            ]
        ),
    )
    change_envelope = ContextBuilder().build(
        request=AgentRunRequest(question="把我的国籍改成法国")
    )
    changed = await change_handler.run(
        envelope=change_envelope,
        route=route,
        runtime=change_runtime,
    )
    assert changed.application_task_mode == "propose_change"
    assert changed.application_proposal_draft["changes"][0]["fieldId"] == "nationality"
    assert changed.application_proposal_draft["changes"][0]["proposedValue"] == "法国"
    assert [call["tool"] for call in changed.tool_calls] == [
        "application_case_search",
        "application_context_read",
        "application_change_propose",
    ]


@pytest.mark.anyio
async def test_model_domain_router_chooses_application_without_phrase_matching():
    chat = PlanningChat(
        [
            '{"domain":"application","confidence":0.98,'
            '"reason_code":"saved_application_required"}',
            '{"domain":"general_policy","confidence":0.97,'
            '"reason_code":"general_guidance_required"}',
        ]
    )
    router = ModelDomainRouteAgent(chat)
    application = ContextBuilder().build(
        request=AgentRunRequest(question="我目前申请的是什么签证呢")
    )
    policy = ContextBuilder().build(
        request=AgentRunRequest(question="学生签证通常需要什么材料？")
    )

    application_route = await router.decide(application)
    policy_route = await router.decide(policy)

    assert application_route.handler_id == "application_assistant"
    assert application_route.workflow_id == "application"
    assert policy_route.handler_id == "basic_qa_react"


@pytest.mark.anyio
async def test_application_workflow_decides_identity_inspection_then_reads_saved_route():
    harness, runtime = harness_and_runtime()
    handler = ApplicationAssistantHandler(
        harness,
        PlanningChat(
            [
                '{"mode":"inspect","inspect_focus":"identity","case_query":null,'
                '"reason_code":"inspect_application_identity"}',
                '{"answer":"你目前正在申请 Student visa。"}',
            ]
        ),
    )
    route = RouteDecision(
        route=AgentRoute.WORKFLOW,
        handler_id="application_assistant",
        workflow_id="application",
        reason_code="saved_application_required",
    )
    envelope = ContextBuilder().build(
        request=AgentRunRequest(question="我目前申请的是什么签证呢")
    )

    result = await handler.run(
        envelope=envelope,
        route=route,
        runtime=runtime,
    )

    assert result.application_task_mode == "inspect"
    assert result.application_proposal_draft is None
    assert "Student visa" in result.answer
    assert [call["tool"] for call in result.tool_calls] == [
        "application_case_search",
        "application_context_read",
    ]


@pytest.mark.anyio
async def test_application_template_review_uses_only_structured_data_and_safe_fallbacks():
    harness, runtime = harness_and_runtime()
    runtime.runtime_scopes.update(
        {
            "tool:application_template_resolve",
            "tool:success_pattern_search",
            "tool:template_compare",
        }
    )
    handler = ApplicationAssistantHandler(
        harness,
        PlanningChat(
            [
                '{"mode":"compare_template","inspect_focus":null,"case_query":null,'
                '"reason_code":"template_comparison_requested"}',
            ]
        ),
    )
    route = RouteDecision(
        route=AgentRoute.WORKFLOW,
        handler_id="application_assistant",
        workflow_id="application",
        reason_code="application_assistance",
    )
    envelope = ContextBuilder().build(
        request=AgentRunRequest(
            question="Compare my application with the Student visa template",
            image_attachments=[
                {
                    "id": "image-1",
                    "name": "passport.png",
                    "media_type": "image/png",
                    "data_url": "data:image/png;base64,AA==",
                    "size": 1,
                }
            ],
        )
    )

    result = await handler.run(envelope=envelope, route=route, runtime=runtime)

    assert result.application_task_mode == "compare_template"
    assert result.application_proposal_draft is None
    assert result.workflow_outcome.proposal_allowed is False
    assert result.workflow_outcome.fallback_reason is None
    assert [call["tool"] for call in result.tool_calls] == [
        "application_case_search",
        "application_context_read",
        "application_template_resolve",
        "success_pattern_search",
        "template_compare",
    ]


@pytest.mark.anyio
async def test_application_summary_uses_full_snapshot_for_grounded_answer():
    harness, runtime = harness_and_runtime()
    snapshot = runtime.application_context["snapshotsByCaseRef"]["case_ref_1"]
    snapshot["fields"].append(
        {
            "id": "passport_number",
            "section": "Identity",
            "label": "Passport number",
            "dataType": "text",
            "required": True,
            "visible": True,
            "value": "",
        }
    )
    snapshot["progress"] = [
        {"id": "details", "title": "Details", "status": "completed"},
        {"id": "documents", "title": "Documents", "status": "in_progress"},
    ]
    snapshot["materials"] = [
        {"id": "passport", "title": "Passport", "status": "missing"}
    ]
    chat = PlanningChat(
        [
            '{"mode":"inspect","inspect_focus":"summary","case_query":null,'
            '"reason_code":"review_application_issues"}',
            '{"answer":"目前可见两个完整性问题：护照号码尚未填写，Passport 材料仍缺失；'
            'Documents 步骤也尚未完成。"}',
        ]
    )
    handler = ApplicationAssistantHandler(harness, chat)
    route = RouteDecision(
        route=AgentRoute.WORKFLOW,
        handler_id="application_assistant",
        workflow_id="application",
        reason_code="saved_application_required",
    )
    envelope = ContextBuilder().build(
        request=AgentRunRequest(question="目前申请是否存在问题呢")
    )

    result = await handler.run(
        envelope=envelope,
        route=route,
        runtime=runtime,
    )

    assert "护照号码" in result.answer
    assert "Passport" in result.answer
    assert '"fields":' in chat.prompts[1]
    assert '"progress":' in chat.prompts[1]
    assert '"materials":' in chat.prompts[1]
    assert [call["tool"] for call in result.tool_calls] == [
        "application_case_search",
        "application_context_read",
    ]
