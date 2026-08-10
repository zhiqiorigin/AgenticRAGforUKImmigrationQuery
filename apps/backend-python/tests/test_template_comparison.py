from app.core.agent_core.application_templates import TemplateComparisonService


def test_student_template_comparison_never_inspects_document_content_or_allows_proposal():
    result = TemplateComparisonService().compare({
        "templateId": "student-visa-application-flow", "templateVersion": 3,
        "fields": [{"id": "nationality", "value": "China"}],
        "materials": [{"id": "passport", "status": "ready", "fileContent": "must be ignored"}],
    })
    assert result["scope"] == "structured_form_and_material_status_only"
    assert result["proposal_allowed"] is False
    assert all(item["proposal_allowed"] is False for item in result["items"])


def test_unknown_template_falls_back_to_human_review():
    result = TemplateComparisonService().compare({"templateId": "other", "templateVersion": 1})
    assert result["status"] == "needs_human_review"
    assert result["fallback_reason"] == "template_version_unsupported"
