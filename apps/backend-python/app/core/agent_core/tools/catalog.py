from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable
from enum import Enum
from typing import Any

from langchain_core.tools import StructuredTool
from pydantic import BaseModel

class AuthorizationMode(str, Enum):
    NONE = "none"
    RUNTIME_SCOPE = "runtime_scope"
    USER_CONFIRMATION = "user_confirmation"
    ADMIN_ONLY = "admin_only"


class SideEffectLevel(str, Enum):
    READ_ONLY = "read_only"
    REVERSIBLE = "reversible"
    CONSEQUENTIAL = "consequential"


ToolExecutor = Callable[[BaseModel, Any], Awaitable[BaseModel]]


class ToolDefinition(BaseModel):
    model_config = {"arbitrary_types_allowed": True}

    name: str
    version: str
    description: str
    input_model: type[BaseModel]
    output_model: type[BaseModel]
    error_model: type[BaseModel]
    allowed_handlers: set[str]
    authorization_mode: AuthorizationMode
    side_effect_level: SideEffectLevel
    idempotent: bool
    timeout_seconds: float
    max_retries: int
    public_label: str
    owner: str
    executor: ToolExecutor
    deprecated: bool = False

    def provider_tool(self) -> StructuredTool:
        def unavailable(**_kwargs):
            raise RuntimeError("Agent tools must be executed through AgentHarness")

        return StructuredTool.from_function(
            func=unavailable,
            name=self.name,
            description=self.description,
            args_schema=self.input_model,
        )


class ToolCatalog:
    def __init__(self, definitions: list[ToolDefinition]):
        self._definitions: dict[str, ToolDefinition] = {}
        for definition in definitions:
            self.register(definition)
        self.validate()

    def register(self, definition: ToolDefinition) -> None:
        if definition.name in self._definitions:
            raise ValueError(f"Duplicate tool name: {definition.name}")
        self._definitions[definition.name] = definition

    def resolve(self, name: str) -> ToolDefinition:
        try:
            definition = self._definitions[name]
        except KeyError as exc:
            raise ValueError(f"Unknown tool: {name}") from exc
        if definition.deprecated:
            raise ValueError(f"Tool is deprecated: {name}")
        return definition

    def visible_for(self, handler_id: str) -> list[ToolDefinition]:
        return [
            item
            for item in self._definitions.values()
            if handler_id in item.allowed_handlers and not item.deprecated
        ]

    def provider_tools(self, handler_id: str):
        return [item.provider_tool() for item in self.visible_for(handler_id)]

    def validate(self) -> None:
        for item in self._definitions.values():
            if not item.name.isidentifier() or item.name.lower() != item.name:
                raise ValueError(f"Tool name must be stable snake_case: {item.name}")
            if not item.description.strip() or not item.allowed_handlers:
                raise ValueError(f"Incomplete tool definition: {item.name}")
            if (
                item.side_effect_level == SideEffectLevel.CONSEQUENTIAL
                and item.authorization_mode == AuthorizationMode.NONE
            ):
                raise ValueError("Consequential tools cannot run without authorization")


def build_tool_catalog(definitions: Iterable[ToolDefinition]) -> ToolCatalog:
    """Compose independently packaged tools into the runtime catalog."""

    return ToolCatalog(list(definitions))
