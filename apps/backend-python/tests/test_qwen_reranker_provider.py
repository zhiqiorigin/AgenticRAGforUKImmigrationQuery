from __future__ import annotations

import pytest

from app.core.model_providers.adapters.qwen_reranker import (
    QwenCrossEncoderRerankProvider,
)
from app.core.model_providers.protocols import RerankDocument


@pytest.fixture
def anyio_backend():
    return "asyncio"


class FakeCrossEncoder:
    def __init__(self, model_name: str, **options):
        self.model_name = model_name
        self.options = options
        self.calls = []

    def predict(self, pairs, **options):
        self.calls.append((pairs, options))
        return [0.0, 2.197224577]


@pytest.mark.anyio
async def test_qwen_reranker_scores_query_document_pairs_without_chat_model():
    instances = []

    def factory(model_name, **options):
        model = FakeCrossEncoder(model_name, **options)
        instances.append(model)
        return model

    provider = QwenCrossEncoderRerankProvider(
        model_name="Qwen/Qwen3-Reranker-0.6B",
        device="cpu",
        max_length=1024,
        batch_size=2,
        model_factory=factory,
    )
    documents = [
        RerankDocument(id="a", title="Overview", content="General information."),
        RerankDocument(id="b", title="Documents", content="A CAS is required."),
    ]

    scores = await provider.rerank(
        query="Student visa CAS documents",
        documents=documents,
    )

    assert [(item.document_id, item.score) for item in scores] == [
        ("a", 0.5),
        ("b", pytest.approx(0.9)),
    ]
    assert instances[0].model_name == "Qwen/Qwen3-Reranker-0.6B"
    assert instances[0].options == {"max_length": 1024, "device": "cpu"}
    assert instances[0].calls[0][0][1] == (
        "Student visa CAS documents",
        "Documents\n\nA CAS is required.",
    )
    assert instances[0].calls[0][1]["batch_size"] == 2


@pytest.mark.anyio
async def test_qwen_reranker_rejects_incomplete_provider_output():
    class IncompleteCrossEncoder(FakeCrossEncoder):
        def predict(self, pairs, **options):
            return [0.5]

    provider = QwenCrossEncoderRerankProvider(
        model_name="test-model",
        model_factory=IncompleteCrossEncoder,
    )

    with pytest.raises(ValueError, match="unexpected number"):
        await provider.rerank(
            query="query",
            documents=[
                RerankDocument(id="a", title="A", content="A"),
                RerankDocument(id="b", title="B", content="B"),
            ],
        )
