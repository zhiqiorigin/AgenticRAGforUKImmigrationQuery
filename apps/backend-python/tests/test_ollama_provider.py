from langchain_core.messages import AIMessage

from app.core.agent_v2.runtime.tracing import final_content_message
from app.core.llm.providers.ollama_provider import OllamaProvider


def test_ollama_provider_applies_output_and_reasoning_limits() -> None:
    provider = OllamaProvider(
        "test-model",
        "http://localhost:11434",
        max_output_tokens=384,
        reasoning=False,
    )

    assert provider._client.num_predict == 384
    assert provider._client.reasoning is False


def test_final_content_message_excludes_model_reasoning() -> None:
    source = AIMessage(
        content="Final answer only.",
        additional_kwargs={"reasoning_content": "private thinking"},
    )

    message = final_content_message(source, name="policy_evidence_agent")

    assert message.content == "Final answer only."
    assert message.name == "policy_evidence_agent"
    assert message.additional_kwargs == {}
