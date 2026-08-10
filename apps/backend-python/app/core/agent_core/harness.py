from __future__ import annotations

import asyncio
import hashlib
import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.core.agent_core.tools.catalog import (
    AuthorizationMode,
    ToolCatalog,
    ToolDefinition,
)
from app.core.agent_core.runtime.events import current_agent_event_emitter
from app.schemas.agent_events import PublicActivityStatus


class ConstraintDecision(str, Enum):
    ALLOWED = "allowed"
    REQUIRES_AUTHORIZATION = "requires_authorization"
    DENIED = "denied"


@dataclass
class HarnessRunContext:
    run_id: str
    handler_id: str
    db: Session
    top_k: int
    knowledge_base_id: str | None
    category: str | None
    user_id: str | None
    case_id: str | None = None
    runtime_scopes: set[str] = field(default_factory=set)
    workflow_id: str | None = None
    allowed_tools: frozenset[str] | None = None
    confirmed_authorizations: set[str] = field(default_factory=set)
    deadline_expired: bool = False
    application_context: dict[str, Any] | None = None
    searched_case_refs: set[str] = field(default_factory=set)
    application_read_receipts: dict[str, dict[str, Any]] = field(default_factory=dict)
    application_snapshots: dict[str, dict[str, Any]] = field(default_factory=dict)


class ToolInvocationResult(BaseModel):
    call_id: str
    tool_name: str
    status: str
    output: dict[str, Any] | None = None
    error: dict[str, Any] | None = None
    attempts: int = 0
    cached: bool = False


class AgentHarness:
    """Only runtime boundary allowed to validate, authorize and execute tools."""

    def __init__(self, catalog: ToolCatalog):
        self.catalog = catalog
        self._completed: dict[str, ToolInvocationResult] = {}
        self._call_counts: dict[tuple[str, str], int] = {}

    def visible_provider_tools(self, handler_id: str):
        return self.catalog.provider_tools(handler_id)

    async def execute(
        self,
        *,
        context: HarnessRunContext,
        call_id: str,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> ToolInvocationResult:
        try:
            from opentelemetry import trace
            tracer = trace.get_tracer("ukvisacompass.agent")
            with tracer.start_as_current_span("agent.tool") as span:
                span.set_attribute("agent.handler", context.handler_id)
                span.set_attribute("tool.name", tool_name)
                result = await self._execute(
                    context=context, call_id=call_id, tool_name=tool_name,
                    arguments=arguments,
                )
                span.set_attribute("tool.status", result.status)
                span.set_attribute("tool.attempts", result.attempts)
                try:
                    from opentelemetry import metrics
                    metrics.get_meter("ukvisacompass.agent").create_counter("ukvc_tool_calls").add(
                        1, {"tool": tool_name, "status": result.status}
                    )
                except ImportError:
                    pass
                return result
        except ImportError:
            return await self._execute(
                context=context, call_id=call_id, tool_name=tool_name,
                arguments=arguments,
            )

    async def _execute(
        self,
        *,
        context: HarnessRunContext,
        call_id: str,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> ToolInvocationResult:
        cache_key = self._idempotency_key(
            run_id=context.run_id,
            tool_name=tool_name,
            arguments=arguments,
        )
        cached = self._completed.get(cache_key)
        if cached is not None:
            return cached.model_copy(update={"call_id": call_id, "cached": True})

        try:
            definition = self.catalog.resolve(tool_name)
        except ValueError:
            return self._error(call_id, tool_name, "unknown_tool", False)

        emitter = current_agent_event_emitter()
        activity_id = (
            emitter.start_tool(definition.name, activity_id=call_id)
            if emitter
            else None
        )
        decision, reason = self._authorize(
            definition=definition,
            context=context,
            arguments=arguments,
        )
        if decision != ConstraintDecision.ALLOWED:
            if emitter:
                emitter.finish_tool(
                    tool_name=definition.name,
                    activity_id=activity_id,
                    status=(
                        PublicActivityStatus.SKIPPED
                        if decision == ConstraintDecision.REQUIRES_AUTHORIZATION
                        else PublicActivityStatus.FAILED
                    ),
                )
            return self._error(
                call_id,
                tool_name,
                reason,
                decision == ConstraintDecision.REQUIRES_AUTHORIZATION,
                status=(
                    "authorization_required"
                    if decision == ConstraintDecision.REQUIRES_AUTHORIZATION
                    else "failed"
                ),
            )
        try:
            validated = definition.input_model.model_validate(arguments)
        except ValidationError:
            if emitter:
                emitter.finish_tool(
                    tool_name=definition.name,
                    activity_id=activity_id,
                    status=PublicActivityStatus.FAILED,
                )
            return self._error(call_id, tool_name, "invalid_arguments", True)

        count_key = (context.run_id, tool_name)
        self._call_counts[count_key] = self._call_counts.get(count_key, 0) + 1
        attempts = 0
        while True:
            attempts += 1
            try:
                output = await asyncio.wait_for(
                    definition.executor(validated, context),
                    timeout=definition.timeout_seconds,
                )
                validated_output = definition.output_model.model_validate(output)
                result = ToolInvocationResult(
                    call_id=call_id,
                    tool_name=tool_name,
                    status="succeeded",
                    output=validated_output.model_dump(mode="json"),
                    attempts=attempts,
                )
                if definition.idempotent:
                    self._completed[cache_key] = result
                if emitter:
                    emitter.finish_tool(
                        tool_name=definition.name,
                        activity_id=call_id,
                        status=PublicActivityStatus.COMPLETED,
                    )
                return result
            except (asyncio.TimeoutError, TimeoutError):
                code = "tool_timeout"
            except (ConnectionError, OSError):
                code = "transient_tool_failure"
            except Exception as exc:
                if emitter:
                    emitter.finish_tool(
                        tool_name=definition.name,
                        activity_id=call_id,
                        status=PublicActivityStatus.FAILED,
                    )
                return self._error(
                    call_id,
                    tool_name,
                    "tool_execution_failed",
                    False,
                    attempts=attempts,
                    error_type=type(exc).__name__,
                )
            if attempts > definition.max_retries:
                if emitter:
                    emitter.finish_tool(
                        tool_name=definition.name,
                        activity_id=call_id,
                        status=PublicActivityStatus.FAILED,
                    )
                return self._error(
                    call_id,
                    tool_name,
                    code,
                    False,
                    attempts=attempts,
                )
            await asyncio.sleep(min(0.1 * attempts, 0.5))

    def _authorize(
        self,
        *,
        definition: ToolDefinition,
        context: HarnessRunContext,
        arguments: dict[str, Any],
    ) -> tuple[ConstraintDecision, str]:
        if context.deadline_expired:
            return ConstraintDecision.DENIED, "run_deadline_exceeded"
        if context.allowed_tools is not None and definition.name not in context.allowed_tools:
            return ConstraintDecision.DENIED, "workflow_tool_not_allowed"
        if context.handler_id not in definition.allowed_handlers:
            return ConstraintDecision.DENIED, "handler_tool_not_allowed"
        if definition.authorization_mode == AuthorizationMode.ADMIN_ONLY:
            return ConstraintDecision.DENIED, "admin_only"
        if definition.authorization_mode == AuthorizationMode.RUNTIME_SCOPE:
            required_scope = f"tool:{definition.name}"
            if required_scope not in context.runtime_scopes:
                return ConstraintDecision.DENIED, "missing_runtime_scope"
        if definition.authorization_mode == AuthorizationMode.USER_CONFIRMATION:
            if definition.name not in context.confirmed_authorizations:
                return ConstraintDecision.REQUIRES_AUTHORIZATION, "user_confirmation_required"
        return ConstraintDecision.ALLOWED, "allowed"

    @staticmethod
    def _idempotency_key(*, run_id: str, tool_name: str, arguments: dict[str, Any]) -> str:
        canonical = json.dumps(arguments, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return f"{run_id}:{tool_name}:{digest}"

    @staticmethod
    def _error(
        call_id: str,
        tool_name: str,
        code: str,
        correctable: bool,
        *,
        attempts: int = 0,
        error_type: str | None = None,
        status: str = "failed",
    ) -> ToolInvocationResult:
        error = {
            "code": code,
            "message": "The tool request could not be completed.",
            "retryable": correctable,
        }
        if error_type:
            error["error_type"] = error_type
        return ToolInvocationResult(
            call_id=call_id,
            tool_name=tool_name,
            status=status,
            error=error,
            attempts=attempts,
        )
