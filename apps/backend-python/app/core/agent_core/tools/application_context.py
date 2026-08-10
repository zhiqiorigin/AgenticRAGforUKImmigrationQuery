from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.agent_core.tools.catalog import (
    AuthorizationMode,
    SideEffectLevel,
    ToolDefinition,
)
from app.core.agent_core.tools.schemas import ToolError


class ApplicationPortfolioItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    caseRef: str
    title: str
    route: str | None = None
    stage: str | None = None
    status: str
    updatedAt: str


class ApplicationCaseSearchInput(BaseModel):
    query: str | None = Field(default=None, max_length=240)


class ApplicationCaseSearchOutput(BaseModel):
    candidates: list[ApplicationPortfolioItem]
    total: int = Field(ge=0)
    hasMore: bool = False
    selectionRequired: bool = False
    boundCaseRef: str | None = None
    activeCaseRef: str | None = None


class ApplicationContextReadInput(BaseModel):
    caseRef: str = Field(min_length=1, max_length=128)
    section: Literal["summary", "fields", "progress", "materials"] = "summary"


class ApplicationContextSnapshot(BaseModel):
    model_config = ConfigDict(extra="allow")

    caseRef: str
    applicationRevision: int = Field(ge=1)
    applicationVersion: int = Field(ge=1)
    templateId: str
    templateVersion: int = Field(ge=1)
    title: str
    route: str | None = None
    stage: str | None = None
    status: str
    fields: list[dict[str, Any]] = Field(default_factory=list)
    progress: list[dict[str, Any]] = Field(default_factory=list)
    materials: list[dict[str, Any]] = Field(default_factory=list)
    readReceipt: dict[str, str]


class ApplicationChangeInput(BaseModel):
    fieldId: str = Field(min_length=1, max_length=120)
    proposedValue: str | None = Field(default=None, max_length=4000)
    reason: str = Field(min_length=1, max_length=600)
    severity: Literal["normal", "requires_confirmation", "conflict"] = "normal"
    citations: list[dict[str, str]] = Field(default_factory=list, max_length=4)


class ApplicationChangeProposeInput(BaseModel):
    caseRef: str = Field(min_length=1, max_length=128)
    changes: list[ApplicationChangeInput] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def unique_fields(self):
        field_ids = [change.fieldId for change in self.changes]
        if len(field_ids) != len(set(field_ids)):
            raise ValueError("A proposal cannot target the same field twice")
        return self


class ApplicationChangeProposeOutput(BaseModel):
    proposalDraft: dict[str, Any]


def _bundle(context) -> dict[str, Any]:
    bundle = context.application_context
    if not isinstance(bundle, dict):
        raise PermissionError("Application context is unavailable for this run")
    expires_at = bundle.get("expiresAt")
    if not isinstance(expires_at, str):
        raise PermissionError("Application context expiry is missing")
    expiry = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
    if expiry <= datetime.now(timezone.utc):
        raise PermissionError("Application context has expired")
    return bundle


class ApplicationCaseSearchTool:
    async def __call__(self, request: ApplicationCaseSearchInput, context):
        bundle = _bundle(context)
        candidates = bundle.get("portfolio", [])
        if not isinstance(candidates, list):
            candidates = []
        query = (request.query or "").strip().lower()
        if query:
            matching = [
                item
                for item in candidates
                if isinstance(item, dict)
                and query
                in " ".join(
                    str(item.get(key, ""))
                    for key in ("title", "route", "stage", "status")
                ).lower()
            ]
            if matching:
                candidates = matching
        refs = {
            str(item.get("caseRef"))
            for item in candidates
            if isinstance(item, dict) and item.get("caseRef")
        }
        context.searched_case_refs.update(refs)
        return ApplicationCaseSearchOutput(
            candidates=candidates,
            total=int(bundle.get("total", len(candidates))),
            hasMore=bool(bundle.get("hasMore")),
            selectionRequired=bool(bundle.get("selectionRequired")),
            boundCaseRef=bundle.get("boundCaseRef"),
            activeCaseRef=bundle.get("activeCaseRef"),
        )


class ApplicationContextReadTool:
    async def __call__(self, request: ApplicationContextReadInput, context):
        bundle = _bundle(context)
        if request.caseRef not in context.searched_case_refs:
            raise PermissionError("Search must return the application before it can be read")
        snapshots = bundle.get("snapshotsByCaseRef", {})
        snapshot = snapshots.get(request.caseRef) if isinstance(snapshots, dict) else None
        if not isinstance(snapshot, dict):
            raise PermissionError("Application reference is not available for this run")
        receipt = {
            "runId": context.run_id,
            "createdAt": datetime.now(timezone.utc).isoformat(),
            "expiresAt": str(bundle["expiresAt"]),
        }
        context.application_read_receipts[request.caseRef] = receipt
        projection = {
            "caseRef": request.caseRef,
            "applicationRevision": snapshot["applicationRevision"],
            "applicationVersion": snapshot["applicationVersion"],
            "templateId": snapshot["templateId"],
            "templateVersion": snapshot["templateVersion"],
            "title": snapshot["title"],
            "route": snapshot.get("route"),
            "stage": snapshot.get("stage"),
            "status": snapshot["status"],
            "fields": snapshot.get("fields", []) if request.section in {"summary", "fields"} else [],
            "progress": snapshot.get("progress", []) if request.section in {"summary", "progress"} else [],
            "materials": snapshot.get("materials", []) if request.section in {"summary", "materials"} else [],
            "readReceipt": receipt,
        }
        # Review tools only receive this structured projection, never the BFF
        # bundle or an uploaded file's content.
        context.application_snapshots[request.caseRef] = projection
        return ApplicationContextSnapshot.model_validate(projection)


class ApplicationChangeProposeTool:
    async def __call__(self, request: ApplicationChangeProposeInput, context):
        bundle = _bundle(context)
        receipt = context.application_read_receipts.get(request.caseRef)
        if not receipt or receipt.get("runId") != context.run_id:
            raise PermissionError("The application must be read in this run before proposing changes")
        expiry = datetime.fromisoformat(str(receipt["expiresAt"]).replace("Z", "+00:00"))
        if expiry <= datetime.now(timezone.utc):
            raise PermissionError("The application read receipt has expired")
        snapshot = bundle["snapshotsByCaseRef"].get(request.caseRef)
        if not isinstance(snapshot, dict):
            raise PermissionError("Application reference is unavailable")
        fields = {
            str(field.get("id")): field
            for field in snapshot.get("fields", [])
            if isinstance(field, dict) and field.get("id")
        }
        changes: list[dict[str, Any]] = []
        for proposed in request.changes:
            field = fields.get(proposed.fieldId)
            if not field:
                raise ValueError(f"Unknown field: {proposed.fieldId}")
            changes.append(
                {
                    "fieldId": proposed.fieldId,
                    "currentValue": field.get("value"),
                    "proposedValue": proposed.proposedValue,
                    "reason": proposed.reason,
                    "severity": proposed.severity,
                    "citations": proposed.citations,
                }
            )
        return ApplicationChangeProposeOutput(
            proposalDraft={
                "caseRef": request.caseRef,
                "baseApplicationRevision": snapshot["applicationRevision"],
                "templateId": snapshot["templateId"],
                "templateVersion": snapshot["templateVersion"],
                "changes": changes,
            }
        )


def application_case_search_definition() -> ToolDefinition:
    return ToolDefinition(
        name="application_case_search",
        version="1.0.0",
        description="Find bounded application summaries for the current user. Never invent a case reference.",
        input_model=ApplicationCaseSearchInput,
        output_model=ApplicationCaseSearchOutput,
        error_model=ToolError,
        allowed_handlers={"application_assistant"},
        authorization_mode=AuthorizationMode.RUNTIME_SCOPE,
        side_effect_level=SideEffectLevel.READ_ONLY,
        idempotent=True,
        timeout_seconds=5,
        max_retries=0,
        public_label="Finding application",
        owner="applications",
        executor=ApplicationCaseSearchTool(),
    )


def application_context_read_definition() -> ToolDefinition:
    return ToolDefinition(
        name="application_context_read",
        version="1.0.0",
        description="Read a selected application's actual versioned schema, submitted values, progress, or materials.",
        input_model=ApplicationContextReadInput,
        output_model=ApplicationContextSnapshot,
        error_model=ToolError,
        allowed_handlers={"application_assistant"},
        authorization_mode=AuthorizationMode.RUNTIME_SCOPE,
        side_effect_level=SideEffectLevel.READ_ONLY,
        idempotent=True,
        timeout_seconds=5,
        max_retries=0,
        public_label="Reviewing application",
        owner="applications",
        executor=ApplicationContextReadTool(),
    )


def application_change_propose_definition() -> ToolDefinition:
    return ToolDefinition(
        name="application_change_propose",
        version="1.0.0",
        description="Create a value-only pending proposal after the same application was read in this run. This never changes official application data.",
        input_model=ApplicationChangeProposeInput,
        output_model=ApplicationChangeProposeOutput,
        error_model=ToolError,
        allowed_handlers={"application_assistant"},
        authorization_mode=AuthorizationMode.RUNTIME_SCOPE,
        side_effect_level=SideEffectLevel.READ_ONLY,
        idempotent=True,
        timeout_seconds=5,
        max_retries=0,
        public_label="Preparing suggested changes",
        owner="applications",
        executor=ApplicationChangeProposeTool(),
    )
