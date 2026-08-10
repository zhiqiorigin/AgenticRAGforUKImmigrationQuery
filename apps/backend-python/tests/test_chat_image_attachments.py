import base64

import pytest
from langchain_core.messages import AIMessage

from app.core.agent_core.context import ContextBuilder
from app.core.agent_core.contracts import AgentImageAttachment, AgentRunRequest
from app.core.agent_core.harness import AgentHarness, HarnessRunContext
from app.core.agent_core.multimodal import human_message
from app.core.agent_core.react import BasicQAReActHandler
from app.core.agent_core.router import ModelDomainRouteAgent, RouteAgent
from app.core.agent_core.service import AgentCoreService
from app.core.agent_core.tools.catalog import build_tool_catalog
from app.schemas.chat import AgenticQueryRequest


PNG_BYTES = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII='
)
DATA_URL = f"data:image/png;base64,{base64.b64encode(PNG_BYTES).decode()}"


@pytest.fixture
def anyio_backend():
    return "asyncio"


def attachment():
    return AgentImageAttachment(
        id="image-1",
        name="visa.png",
        media_type="image/png",
        data_url=DATA_URL,
        size=len(PNG_BYTES),
        width=1,
        height=1,
    )


def test_agentic_request_validates_image_data_and_size():
    request = AgenticQueryRequest(
        question="Read this image",
        image_attachments=[attachment().model_dump()],
    )
    assert request.image_attachments[0].size == len(PNG_BYTES)

    with pytest.raises(ValueError):
        AgenticQueryRequest(
            question="Read this image",
            image_attachments=[{**attachment().model_dump(), "size": 1}],
        )


def test_multimodal_message_keeps_text_and_image_in_separate_blocks():
    message = human_message("Describe this", [attachment()])
    assert message.content[0] == {"type": "text", "text": "Describe this"}
    assert message.content[1] == {"type": "image_url", "image_url": DATA_URL}


def test_agent_service_normalizes_api_attachment_models():
    api_request = AgenticQueryRequest(
        question="Read this image",
        image_attachments=[attachment().model_dump()],
    )

    normalized = AgentCoreService._normalize_image_attachments(
        api_request.image_attachments
    )

    assert normalized == [attachment()]


class VisionChat:
    provider = "fake"
    model_name = "vision"

    def __init__(self):
        self.planning_messages = None
        self.answer_messages = None

    async def ainvoke(self, messages, *, tools=None, tool_choice=None):
        self.planning_messages = messages
        return AIMessage(content="READY_TO_ANSWER")

    async def astream_messages(self, messages):
        self.answer_messages = messages
        yield "I can read the attached image."


class VisionRouteChat:
    provider = "fake"
    model_name = "vision-router"

    async def ainvoke(self, messages, *, tools=None, tool_choice=None):
        return AIMessage(
            content=(
                '{"domain":"visual_question","confidence":0.99,'
                '"reason_code":"attached_image_understanding"}'
            )
        )


@pytest.mark.anyio
async def test_visual_question_routes_to_general_react_handler():
    envelope = ContextBuilder().build(
        request=AgentRunRequest(
            question="What is shown in this image?",
            image_attachments=[attachment()],
        )
    )

    route = await ModelDomainRouteAgent(VisionRouteChat()).decide(envelope)

    assert route.handler_id == "basic_qa_react"
    assert route.workflow_id is None


@pytest.mark.anyio
async def test_visual_react_answer_does_not_force_policy_search():
    chat = VisionChat()
    request = AgentRunRequest(
        question="What is shown in this image?",
        image_attachments=[attachment()],
    )
    builder = ContextBuilder()
    envelope = builder.build(request=request)
    route = RouteAgent().decide(envelope)
    handler = BasicQAReActHandler(
        chat=chat,
        harness=AgentHarness(build_tool_catalog([])),
        context_builder=builder,
    )

    result = await handler.run(
        envelope=envelope,
        route=route,
        runtime=HarnessRunContext(
            run_id=envelope.run_id,
            handler_id=route.handler_id,
            db=object(),
            top_k=5,
            knowledge_base_id=None,
            category=None,
            user_id=None,
        ),
    )

    assert result.answer == "I can read the attached image."
    assert result.tool_calls == []
    assert chat.planning_messages[1].content[1]["image_url"] == DATA_URL
    assert chat.answer_messages[1].content[1]["image_url"] == DATA_URL
