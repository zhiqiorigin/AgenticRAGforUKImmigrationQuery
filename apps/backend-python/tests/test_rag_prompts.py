from app.core.agent_v2.prompts import EVIDENCE_ANSWER_SYSTEM_PROMPT, build_evidence_answer_prompt
from app.core.rag.prompts import RAG_SYSTEM_PROMPT, build_rag_prompt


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


def test_evidence_answer_prompt_enforces_accepted_evidence_only():
    prompt = build_evidence_answer_prompt(
        question="Can I apply?",
        accepted_evidence="Applicants must provide document A.",
    )

    assert "complete and exclusive evidence set" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "Do not rely on model memory" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "<accepted_evidence>" in prompt
    assert "Applicants must provide document A." in prompt
    assert "delete every claim that is not explicitly supported" in prompt
    assert "natural, direct, user-facing style" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "respond as a knowledgeable assistant" in prompt
    assert "omit commentary about the internal answering process" in prompt
    assert "Direct conclusion" in prompt
    assert "Conditions" in prompt
    assert "Key requirements" in prompt
    assert "GOV.UK basis" in prompt
    assert prompt.index("Direct conclusion") < prompt.index("Conditions")
    assert prompt.index("Conditions") < prompt.index("Key requirements")
    assert prompt.index("Key requirements") < prompt.index("GOV.UK basis")
    assert "Omit a section when the accepted evidence contains nothing relevant" in prompt
