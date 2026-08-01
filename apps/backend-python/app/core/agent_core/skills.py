from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, model_validator


class SkillActivation(str, Enum):
    EXPLICIT = "explicit"
    ROUTER = "router"
    HANDLER = "handler"


class SkillDefinition(BaseModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    version: str
    description: str
    applicable_handlers: set[str]
    activation: SkillActivation
    instruction_template: str
    required_context_fields: set[str] = Field(default_factory=set)
    optional_context_fields: set[str] = Field(default_factory=set)
    requested_tools: set[str] = Field(default_factory=set)
    output_contract: str | None = None
    dependencies: set[str] = Field(default_factory=set)
    conflicts: set[str] = Field(default_factory=set)
    priority: int = 0
    token_budget: int = Field(default=800, ge=1)

    @model_validator(mode="after")
    def validate_relationships(self) -> "SkillDefinition":
        if self.id in self.dependencies or self.id in self.conflicts:
            raise ValueError("A skill cannot depend on or conflict with itself")
        return self


class SkillCatalog:
    def __init__(self, definitions: list[SkillDefinition] | None = None):
        self._definitions: dict[str, SkillDefinition] = {}
        for definition in definitions or []:
            self.register(definition)

    def register(self, definition: SkillDefinition) -> None:
        if definition.id in self._definitions:
            raise ValueError(f"Duplicate skill id: {definition.id}")
        self._definitions[definition.id] = definition

    def get(self, skill_id: str) -> SkillDefinition:
        try:
            return self._definitions[skill_id]
        except KeyError as exc:
            raise ValueError(f"Unknown skill id: {skill_id}") from exc


class SkillResolver:
    def __init__(self, catalog: SkillCatalog):
        self._catalog = catalog

    def resolve(
        self,
        *,
        candidate_ids: list[str],
        handler_id: str,
        handler_tool_allowlist: set[str],
        available_context_fields: set[str],
        token_budget: int,
    ) -> list[SkillDefinition]:
        resolved = [self._catalog.get(skill_id) for skill_id in candidate_ids]
        ids = {item.id for item in resolved}
        for item in resolved:
            if handler_id not in item.applicable_handlers:
                raise ValueError(f"Skill {item.id} is not allowed for handler {handler_id}")
            if not item.dependencies <= ids:
                raise ValueError(f"Skill {item.id} has unresolved dependencies")
            if item.conflicts & ids:
                raise ValueError(f"Skill {item.id} conflicts with another active skill")
            if not item.requested_tools <= handler_tool_allowlist:
                raise ValueError(f"Skill {item.id} cannot expand the handler tool allowlist")
            if not item.required_context_fields <= available_context_fields:
                raise ValueError(f"Skill {item.id} is missing required context")
        ordered = sorted(resolved, key=lambda item: (-item.priority, item.id))
        if sum(item.token_budget for item in ordered) > token_budget:
            raise ValueError("Resolved skills exceed the skill token budget")
        return ordered
