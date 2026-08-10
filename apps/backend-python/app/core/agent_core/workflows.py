"""Machine-readable workflow contracts for the production LangGraph router.

The contracts are deliberately used both in prompts and at runtime.  A model may
select a workflow, but it cannot expand that workflow's data or tool privileges.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WorkflowCapability:
    workflow_id: str
    handler_id: str
    purpose: str
    allowed_tools: frozenset[str]
    allowed_context: frozenset[str]
    forbidden: tuple[str, ...]
    fallback: str


WORKFLOW_CAPABILITIES: dict[str, WorkflowCapability] = {
    "policy": WorkflowCapability(
        workflow_id="policy",
        handler_id="basic_qa_react",
        purpose="Answer UK immigration policy questions with GOV.UK-backed evidence.",
        allowed_tools=frozenset({"knowledge_base_search"}),
        allowed_context=frozenset({"request", "conversation", "known_facts", "evidence"}),
        forbidden=(
            "read saved application snapshots",
            "read success-case patterns",
            "modify application data",
        ),
        fallback="clarify_or_safe_policy_response",
    ),
    "application": WorkflowCapability(
        workflow_id="application",
        handler_id="application_assistant",
        purpose="Review structured application fields and material statuses, or prepare a user-confirmed change draft.",
        allowed_tools=frozenset(
            {
                "application_case_search",
                "application_context_read",
                "application_template_resolve",
                "success_pattern_search",
                "template_compare",
                "application_change_propose",
            }
        ),
        allowed_context=frozenset({"request", "application_context"}),
        forbidden=(
            "read image, PDF, or attachment contents",
            "auto-modify an application",
            "infer facts absent from the form",
        ),
        fallback="clarify_or_human_review",
    ),
    "general_qa": WorkflowCapability(
        workflow_id="general_qa",
        handler_id="general_qa",
        purpose="Answer ordinary non-immigration questions without accessing sensitive case data.",
        allowed_tools=frozenset(),
        allowed_context=frozenset({"request", "general_conversation_summary"}),
        forbidden=(
            "load application context",
            "load durable immigration facts",
            "call immigration tools",
        ),
        fallback="honest_uncertainty_or_reclassify",
    ),
}


def capability_for_handler(handler_id: str) -> WorkflowCapability:
    for capability in WORKFLOW_CAPABILITIES.values():
        if capability.handler_id == handler_id:
            return capability
    raise ValueError(f"No workflow capability registered for handler: {handler_id}")
