import base64
import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.citation import Citation


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000)
    system_prompt: str | None = None


class ChatResponse(BaseModel):
    answer: str
    model: str


class RAGQueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=5000)
    top_k: int = Field(default=10, ge=1, le=20)
    knowledge_base_id: str | None = None
    conversation_id: str | None = None
    user_id: str | None = None
    case_id: str | None = None
    category: str | None = None
    known_facts: dict[str, Any] = Field(default_factory=dict)
    prior_intent: str | None = None
    system_prompt: str | None = None
    run_id: str | None = Field(default=None, min_length=1, max_length=128)


class AgenticQueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(..., min_length=1, max_length=5000)
    knowledge_base_id: str | None = None
    conversation_id: str | None = None
    user_id: str | None = None
    case_id: str | None = None
    run_id: str | None = Field(default=None, min_length=1, max_length=128)
    after_sequence: int = Field(default=-1, ge=-1)
    application_context: dict[str, Any] | None = None
    image_attachments: list["ImageAttachmentInput"] = Field(default_factory=list, max_length=4)


class ImageAttachmentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=160)
    media_type: Literal["image/jpeg", "image/png", "image/webp"]
    data_url: str = Field(min_length=32, max_length=5_600_000)
    size: int = Field(gt=0, le=4 * 1024 * 1024)
    width: int | None = Field(default=None, gt=0, le=20_000)
    height: int | None = Field(default=None, gt=0, le=20_000)

    @model_validator(mode="after")
    def validate_data(self):
        prefix = f"data:{self.media_type};base64,"
        if not self.data_url.startswith(prefix):
            raise ValueError("image media type does not match its data URL")
        encoded = self.data_url[len(prefix):]
        if not re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", encoded):
            raise ValueError("image is not valid base64 data")
        decoded = base64.b64decode(encoded, validate=True)
        if len(decoded) != self.size:
            raise ValueError("image size does not match decoded data")
        signatures = {
            "image/png": decoded.startswith(b"\x89PNG\r\n\x1a\n"),
            "image/jpeg": decoded.startswith(b"\xff\xd8\xff"),
            "image/webp": len(decoded) >= 12
            and decoded[:4] == b"RIFF"
            and decoded[8:12] == b"WEBP",
        }
        if not signatures[self.media_type]:
            raise ValueError("image bytes do not match the declared media type")
        return self


class AgentState(BaseModel):
    mode: str = "rag"
    needs_clarification: bool = False
    intent: str | None = None
    selected_categories: list[str] = Field(default_factory=list)
    alternate_categories: list[str] = Field(default_factory=list)
    selected_topic_slug: str | None = None
    selected_topic_name: str | None = None
    selected_topics: list[str] = Field(default_factory=list)
    selected_namespace: str | None = None
    alternate_namespaces: list[str] = Field(default_factory=list)
    selected_tool: str | None = None
    matched_rule_id: str | None = None
    extracted_facts: dict[str, Any] = Field(default_factory=dict)
    missing_facts: list[str] = Field(default_factory=list)
    asked_missing_facts: list[str] = Field(default_factory=list)
    asked_missing_fact_keys: list[str] = Field(default_factory=list)
    next_question: str | None = None
    verification_status: str | None = None
    verification_checks: list[str] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    reflection_verdict: str | None = None
    reflection_checks: dict[str, bool] = Field(default_factory=dict)
    revision_instructions: str | None = None
    reflection_attempt_count: int = 0
    evidence_sufficiency: str | None = None
    next_action: str | None = None
    query_plan: dict[str, Any] = Field(default_factory=dict)
    retrieval_plan: dict[str, Any] = Field(default_factory=dict)
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    retrieval_trace: list[dict[str, Any]] = Field(default_factory=list)
    evidence_pack_summary: dict[str, Any] = Field(default_factory=dict)
    critic_verdict: str | None = None
    evidence_gate_verdict: str | None = None
    retrieval_passes: list[dict[str, Any]] = Field(default_factory=list)
    termination_reason: str | None = None
    failure_stage: str | None = None
    retry_count: int = 0
    revision_count: int = 0
    run_trace: dict[str, Any] = Field(default_factory=dict)
    node_traces: list[dict[str, Any]] = Field(default_factory=list)
    agent_io_trace: list[dict[str, Any]] = Field(default_factory=list)
    token_usage: dict[str, int] = Field(default_factory=dict)


class RAGQueryResponse(BaseModel):
    question: str
    answer: str
    citations: list[Citation]
    retrieval_count: int
    agent_state: AgentState
    conversation_id: str | None = None
    application_proposal_draft: dict[str, Any] | None = None
    selected_application_case_ref: str | None = None
    application_task_mode: str | None = None
    application_case_selection: dict[str, Any] | None = None
    private_observability: dict[str, Any] | None = None
