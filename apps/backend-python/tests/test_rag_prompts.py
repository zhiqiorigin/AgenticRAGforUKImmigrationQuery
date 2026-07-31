from app.core.agent_v2.prompts import (
    CRITIC_SYSTEM_PROMPT,
    EVIDENCE_ANSWER_SYSTEM_PROMPT,
    QUERY_UNDERSTANDING_SYSTEM_PROMPT,
    build_evidence_answer_prompt,
    build_query_understanding_prompt,
)
from app.core.rag.prompts import RAG_BASIC_SYSTEM_PROMPT, RAG_SYSTEM_PROMPT, build_basic_rag_prompt, build_rag_prompt


def test_basic_rag_prompt_is_plain_baseline_prompt():
    prompt = build_basic_rag_prompt(
        question="Can I appeal if my visa was refused?",
        context="[1] Appeal against a visa or immigration decision",
    )

    assert "provided GOV.UK context" in RAG_BASIC_SYSTEM_PROMPT
    assert "as helpfully as possible" in RAG_BASIC_SYSTEM_PROMPT
    assert "Every concrete claim" not in RAG_BASIC_SYSTEM_PROMPT
    assert "Evidence-first procedure" not in RAG_BASIC_SYSTEM_PROMPT
    assert "GOV.UK context:" in prompt
    assert "Question:" in prompt
    assert "Answer the question using the GOV.UK context above." in prompt
    assert "Identify which snippet lines directly support" not in prompt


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
        task_frame={
            "intent_summary": "documents: answer the user's document question",
            "mentioned_entities": ["Student visa"],
        },
    )

    assert "complete and exclusive evidence set" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "Do not rely on model memory" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "Answer contract" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "must be entailed by accepted evidence" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "Never add unsupported facts" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "task frame, answer requirements, retrieval targets, and coverage map" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "Do not begin with or use phrases" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "Do not add generic currentness" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "overrides the generic RAG style reminder" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "Based on the snippets" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "Do not mention snippets, provided evidence, accepted evidence" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "complete but focused level of detail" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "Do not impose a fixed sentence, paragraph, or bullet limit" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "distinguish items that are always required from items that are conditional" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "Do not collapse several distinct supported documents" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "Return clean GitHub-Flavored Markdown" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "each item on its own line using standard Markdown `- ` syntax" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "never use inline bullet glyphs such as `•`" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "without wrapping the answer in a code fence" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "<accepted_evidence>" in prompt
    assert "Applicants must provide document A." in prompt
    assert "delete every claim that is not explicitly supported" in prompt
    assert "natural, direct, user-facing style" in EVIDENCE_ANSWER_SYSTEM_PROMPT
    assert "Write the final answer" in prompt
    assert "Start with a direct answer to the user's exact question" in prompt
    assert "Match the amount of detail to the task rather than a fixed length" in prompt
    assert "include every material relevant item explicitly supported by accepted evidence" in prompt
    assert "preserve that distinction instead of replacing the conditional list with a generic caveat" in prompt
    assert "Format the answer as clean Markdown" in prompt
    assert "every list item on a separate line beginning with `- `" in prompt
    assert "Do not use inline `•` characters" in prompt
    assert "## Always required" in prompt
    assert "## Depending on your circumstances" in prompt
    assert "Never format a list as `* first item * second item`" in prompt
    assert "put the supported conclusion, amount, or time-frame first" in prompt
    assert "Mention uncovered points only when the user asked for them" in prompt
    assert "Do not use the user question, task frame, route id, retrieval target" in prompt
    assert "Do not mention snippets, provided evidence, accepted evidence" in prompt
    assert "Keep conditions attached to conclusions" in prompt
    assert "<task_frame>" in prompt
    assert "Student visa" in prompt
    assert "Before answering:" not in prompt
    assert "Faithfulness checklist" not in prompt


def test_query_understanding_prompt_is_task_planning_not_only_routing():
    prompt = build_query_understanding_prompt(
        question="Can I switch from a Standard Visitor visa to a Skilled Worker visa?",
        topic_slugs=["work-visas", "tourist-short-stay-visas"],
        retrieval_namespaces=["work-visas", "tourist-short-stay-visas"],
    )

    assert "Task Understanding and Tool Planning Agent" in QUERY_UNDERSTANDING_SYSTEM_PROMPT
    assert "understand the user's immigration task before retrieval" in QUERY_UNDERSTANDING_SYSTEM_PROMPT
    assert "concrete task and evidence needs" in QUERY_UNDERSTANDING_SYSTEM_PROMPT
    assert "route slugs as auxiliary retrieval hints" in QUERY_UNDERSTANDING_SYSTEM_PROMPT
    assert "transitions between routes" in QUERY_UNDERSTANDING_SYSTEM_PROMPT
    assert "Planning contract" in QUERY_UNDERSTANDING_SYSTEM_PROMPT
    assert "every distinct GOV.UK evidence source" in QUERY_UNDERSTANDING_SYSTEM_PROMPT
    assert "Preserve the distinction" in QUERY_UNDERSTANDING_SYSTEM_PROMPT
    assert "do not turn a topic slug" in QUERY_UNDERSTANDING_SYSTEM_PROMPT
    assert "Task understanding rules" in prompt
    assert "destination route's switching guidance" in prompt
    assert "planned answer point, comparison, fee source, or route transition" in prompt


def test_critic_prompt_verifies_task_completion_from_accepted_evidence():
    assert "Reflection Agent" in CRITIC_SYSTEM_PROMPT
    assert "task frame and accepted GOV.UK evidence only" in CRITIC_SYSTEM_PROMPT
    assert "Do not re-run retrieval" in CRITIC_SYSTEM_PROMPT
    assert "requirement IDs" in CRITIC_SYSTEM_PROMPT
    assert "unsupported_claims" in CRITIC_SYSTEM_PROMPT
    assert "exact contiguous quotes" in CRITIC_SYSTEM_PROMPT
    assert "inspect the first sentence first" in CRITIC_SYSTEM_PROMPT
    assert "Verification contract" in CRITIC_SYSTEM_PROMPT
    assert "Verify that each material answer claim is supported" in CRITIC_SYSTEM_PROMPT
    assert "Verify the first-sentence conclusion" in CRITIC_SYSTEM_PROMPT
    assert "Flag supported required points" in CRITIC_SYSTEM_PROMPT
    assert "Flag route or topic mismatch" in CRITIC_SYSTEM_PROMPT
    assert "Distinguish answer-generation issues from retrieval gaps" in CRITIC_SYSTEM_PROMPT
