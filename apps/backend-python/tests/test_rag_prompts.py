from app.core.agent.reflection.response_finalizer import AgentResponseFinalizer
from app.core.rag.prompts import RAG_SYSTEM_PROMPT, build_rag_prompt
from app.schemas.citation import Citation


def test_rag_system_prompt_requires_direct_evidence_and_hides_internal_labels():
    assert "Every concrete claim" in RAG_SYSTEM_PROMPT
    assert "directly supported by a snippet" in RAG_SYSTEM_PROMPT
    assert "Do not add examples" in RAG_SYSTEM_PROMPT
    assert "Do not answer from adjacent-topic snippets" in RAG_SYSTEM_PROMPT
    assert "Do not refuse just because the snippets are not exhaustive" in RAG_SYSTEM_PROMPT
    assert "only when no snippet directly supports" in RAG_SYSTEM_PROMPT
    assert "First identify the exact snippet lines" in RAG_SYSTEM_PROMPT
    assert "remove any sentence whose key conclusion cannot be traced to a snippet" in RAG_SYSTEM_PROMPT
    assert "Do not mention internal retrieval instructions" in RAG_SYSTEM_PROMPT
    assert "evaluation metrics" in RAG_SYSTEM_PROMPT


def test_build_rag_prompt_keeps_context_and_question_separate():
    prompt = build_rag_prompt(
        question="Can I appeal if my visa was refused?",
        context="[1] Appeal against a visa or immigration decision",
    )

    assert "GOV.UK snippets:" in prompt
    assert "User question:" in prompt
    assert "Can I appeal if my visa was refused?" in prompt
    assert "Identify which snippet lines directly support" in prompt
    assert "give that supported answer instead of refusing" in prompt
    assert "Remove any sentence that depends on outside knowledge" in prompt
    assert "Answer only from the snippets above" in prompt


def test_revision_template_sanitizes_internal_revision_instructions():
    finalizer = AgentResponseFinalizer()
    answer = finalizer.revise_answer_once(
        question="What documents do I need?",
        answer="Unsupported draft answer.",
        revision_instructions="Revise the answer so every policy claim is supported by the evidence pack.",
        citations=[
            Citation(
                source_id="chunk-1",
                title="Student visa",
                url="https://www.gov.uk/student-visa",
                section_title="Documents you must provide",
                snippet="You must provide a current passport and a Confirmation of Acceptance for Studies.",
                score=0.9,
            )
        ],
    )

    assert answer.startswith("I can answer this only from the retrieved GOV.UK evidence")
    assert "revision" not in answer.lower()
    assert "unsupported" not in answer.lower()
    assert "Check the cited GOV.UK page before applying" in answer
