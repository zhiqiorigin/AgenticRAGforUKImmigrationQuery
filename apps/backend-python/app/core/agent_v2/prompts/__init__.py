"""Agent-specific prompts for the agent_v2 LangGraph."""

from app.core.agent_v2.prompts.critic import CRITIC_SYSTEM_PROMPT, build_critic_prompt
from app.core.agent_v2.prompts.evidence_answer import (
    EVIDENCE_ANSWER_SYSTEM_PROMPT,
    NO_EVIDENCE_ANSWER,
    build_evidence_answer_prompt,
)
from app.core.agent_v2.prompts.query_understanding import (
    QUERY_UNDERSTANDING_SYSTEM_PROMPT,
    build_query_understanding_prompt,
)

__all__ = [
    "CRITIC_SYSTEM_PROMPT",
    "EVIDENCE_ANSWER_SYSTEM_PROMPT",
    "NO_EVIDENCE_ANSWER",
    "QUERY_UNDERSTANDING_SYSTEM_PROMPT",
    "build_critic_prompt",
    "build_evidence_answer_prompt",
    "build_query_understanding_prompt",
]
