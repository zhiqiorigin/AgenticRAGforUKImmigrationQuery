"""Read-only tools used by the structured application review workflow."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from app.core.agent_core.application_templates import TemplateComparisonService
from app.core.agent_core.tools.application_context import _bundle
from app.core.agent_core.tools.catalog import (
    AuthorizationMode,
    SideEffectLevel,
    ToolDefinition,
)
from app.core.agent_core.tools.schemas import ToolError


class ApplicationReviewCaseInput(BaseModel):
    caseRef: str = Field(min_length=1, max_length=128)


class ApplicationTemplateResolveOutput(BaseModel):
    caseRef: str
    templateId: str
    templateVersion: int = Field(ge=1)
    supported: bool
    reviewScope: Literal["structured_form_and_material_status_only"]


class SuccessPatternSearchOutput(BaseModel):
    caseRef: str
    status: Literal["available", "unavailable"]
    patterns: list[dict[str, Any]] = Field(default_factory=list)
    fallbackReason: str | None = None


class TemplateCompareOutput(BaseModel):
    caseRef: str
    comparison: dict[str, Any]


def _read_snapshot(context, case_ref: str) -> dict[str, Any]:
    _bundle(context)
    receipt = context.application_read_receipts.get(case_ref)
    snapshot = context.application_snapshots.get(case_ref)
    if not receipt or not snapshot:
        raise PermissionError("The application must be read in this run before review")
    return snapshot


class ApplicationTemplateResolveTool:
    async def __call__(self, request: ApplicationReviewCaseInput, context):
        snapshot = _read_snapshot(context, request.caseRef)
        supported = (
            snapshot.get("templateId") == "student-visa-application-flow"
            and snapshot.get("templateVersion") == 3
        )
        return ApplicationTemplateResolveOutput(
            caseRef=request.caseRef,
            templateId=str(snapshot["templateId"]),
            templateVersion=int(snapshot["templateVersion"]),
            supported=supported,
            reviewScope="structured_form_and_material_status_only",
        )


class SuccessPatternSearchTool:
    """Return approved, de-identified reference patterns only, never raw cases."""

    async def __call__(self, request: ApplicationReviewCaseInput, context):
        snapshot = _read_snapshot(context, request.caseRef)
        if (
            snapshot.get("templateId") != "student-visa-application-flow"
            or snapshot.get("templateVersion") != 3
        ):
            return SuccessPatternSearchOutput(
                caseRef=request.caseRef,
                status="unavailable",
                fallbackReason="template_version_unsupported",
            )
        # This is intentionally a safe seed contract. A persistent repository can
        # replace it later without exposing any raw successful application data.
        return SuccessPatternSearchOutput(
            caseRef=request.caseRef,
            status="available",
            patterns=[
                {
                    "patternId": "student-v3-readiness-baseline",
                    "source": "approved_deidentified_reference_pattern",
                    "guidance": "Compare required structured fields and material statuses only.",
                }
            ],
        )


class TemplateCompareTool:
    def __init__(self, service: TemplateComparisonService | None = None):
        self._service = service or TemplateComparisonService()

    async def __call__(self, request: ApplicationReviewCaseInput, context):
        return TemplateCompareOutput(
            caseRef=request.caseRef,
            comparison=self._service.compare(_read_snapshot(context, request.caseRef)),
        )


def _definition(name: str, description: str, output_model, executor) -> ToolDefinition:
    return ToolDefinition(
        name=name,
        version="1",
        description=description,
        input_model=ApplicationReviewCaseInput,
        output_model=output_model,
        error_model=ToolError,
        allowed_handlers={"application_assistant"},
        authorization_mode=AuthorizationMode.RUNTIME_SCOPE,
        side_effect_level=SideEffectLevel.READ_ONLY,
        idempotent=True,
        timeout_seconds=5,
        max_retries=0,
        public_label="Reviewing application readiness",
        owner="application_review",
        executor=executor,
    )


def application_template_resolve_definition() -> ToolDefinition:
    return _definition(
        "application_template_resolve",
        "Resolve the reviewed application's template version. Structured metadata only.",
        ApplicationTemplateResolveOutput,
        ApplicationTemplateResolveTool(),
    )


def success_pattern_search_definition() -> ToolDefinition:
    return _definition(
        "success_pattern_search",
        "Read approved de-identified success patterns for a compatible template.",
        SuccessPatternSearchOutput,
        SuccessPatternSearchTool(),
    )


def template_compare_definition() -> ToolDefinition:
    return _definition(
        "template_compare",
        "Compare structured form fields and material statuses with the resolved template.",
        TemplateCompareOutput,
        TemplateCompareTool(),
    )
