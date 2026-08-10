from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal


ComparisonStatus = Literal["complete", "missing", "needs_confirmation", "needs_review", "not_applicable"]


@dataclass(frozen=True)
class ComparisonItem:
    item_id: str
    status: ComparisonStatus
    message: str
    field_id: str | None = None
    material_id: str | None = None
    decision_source: Literal["template"] = "template"
    proposal_allowed: bool = False

    def as_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


class TemplateComparisonService:
    """Deterministic, content-free readiness checks for Student visa form v3.

    This service deliberately receives only structured field/material metadata.
    It does not inspect uploads, image attachments, or document contents.
    """

    _student_template = ("student-visa-application-flow", 3)
    _required_fields = ("nationality", "passport_status", "application_location", "has_cas", "cas_reference", "course", "course_level", "needs_atas", "under_18", "recent_financial_sponsorship")
    _required_materials = ("passport",)

    def compare(self, snapshot: dict[str, Any]) -> dict[str, Any]:
        template = (snapshot.get("templateId"), snapshot.get("templateVersion"))
        if template != self._student_template:
            return {
                "status": "needs_human_review",
                "fallback_reason": "template_version_unsupported",
                "proposal_allowed": False,
                "items": [],
            }
        fields = {str(x.get("id")): x for x in snapshot.get("fields", []) if isinstance(x, dict)}
        materials = {str(x.get("id")): x for x in snapshot.get("materials", []) if isinstance(x, dict)}
        items: list[ComparisonItem] = []
        for field_id in self._required_fields:
            field = fields.get(field_id)
            value = str(field.get("value") or "").strip() if field else ""
            items.append(ComparisonItem(field_id, "complete" if value else "missing", "Field is present." if value else "Confirm or complete this form field.", field_id=field_id))
        for material_id in self._required_materials:
            material = materials.get(material_id)
            ready = material and material.get("status") == "ready"
            items.append(ComparisonItem(material_id, "complete" if ready else "needs_review", "Material status is ready." if ready else "Review the material status; file content was not inspected.", material_id=material_id))
        return {
            "status": "complete" if all(item.status == "complete" for item in items) else "needs_review",
            "fallback_reason": None,
            "proposal_allowed": False,
            "scope": "structured_form_and_material_status_only",
            "items": [item.as_dict() for item in items],
        }
