from __future__ import annotations

from typing import TYPE_CHECKING, Any, Protocol

from pydantic import BaseModel, Field

from app.core.agent_core.tools.catalog import (
    AuthorizationMode,
    SideEffectLevel,
    ToolDefinition,
)
from app.core.agent_core.tools.schemas import ToolError

if TYPE_CHECKING:
    from app.core.agent_core.harness import HarnessRunContext


class ApplicationContextReadInput(BaseModel):
    section: str = Field(
        default="summary",
        pattern=r"^(summary|facts|progress|materials)$",
        description="The bounded part of the current application needed for this task.",
    )


class ApplicationContextSnapshot(BaseModel):
    case_id: str
    status: str
    route: str | None = None
    stage: str | None = None
    known_facts: dict[str, Any] = Field(default_factory=dict)
    missing_facts: list[str] = Field(default_factory=list)
    progress_summary: dict[str, Any] = Field(default_factory=dict)


class ApplicationContextProvider(Protocol):
    async def read(
        self,
        *,
        case_id: str,
        user_id: str,
        section: str,
    ) -> ApplicationContextSnapshot: ...


class ApplicationContextReadTool:
    """Authorized adapter around the application/case API."""

    def __init__(self, provider: ApplicationContextProvider):
        self._provider = provider

    async def __call__(
        self,
        request: ApplicationContextReadInput,
        context: HarnessRunContext,
    ) -> ApplicationContextSnapshot:
        if not context.case_id or not context.user_id:
            raise PermissionError("Application context requires an owned case scope")
        return await self._provider.read(
            case_id=context.case_id,
            user_id=context.user_id,
            section=request.section,
        )


def application_context_read_definition(
    executor: ApplicationContextReadTool,
) -> ToolDefinition:
    return ToolDefinition(
        name="application_context_read",
        version="1.0.0",
        description=(
            "Read a bounded, authorized view of the user's current visa application when "
            "the question explicitly depends on its facts, progress, or materials. The "
            "active case is supplied by the runtime authorization scope; never request or "
            "invent a case identifier. This tool is read-only and is unavailable to basic "
            "policy QA."
        ),
        input_model=ApplicationContextReadInput,
        output_model=ApplicationContextSnapshot,
        error_model=ToolError,
        allowed_handlers={"application_context_react"},
        authorization_mode=AuthorizationMode.RUNTIME_SCOPE,
        side_effect_level=SideEffectLevel.READ_ONLY,
        idempotent=True,
        timeout_seconds=15,
        max_retries=1,
        public_label="Reading application context",
        owner="applications",
        executor=executor,
    )
