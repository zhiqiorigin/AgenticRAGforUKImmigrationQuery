from app.core.rules.fee_rule_service import FeeRuleService


def test_fee_rule_service_matches_family_spouse_outside_uk():
    match = FeeRuleService().match(
        category="family-visas",
        intent="fees",
        facts={"relationship": "spouse", "application_location": "outside_uk"},
    )

    assert match is not None
    assert match.rule.id == "family_partner_parent_child_outside_uk"
    assert match.rule.amount == "GBP 2,064"
    assert "spouse" in match.answer
    assert "Route to Settlement" in match.answer
    assert "home-office-immigration-and-nationality-fees-8-april-2026" in match.citation.url


def test_fee_rule_service_matches_family_partner_inside_uk():
    match = FeeRuleService().match(
        category="family-visas",
        intent="fees",
        facts={"relationship": "partner", "application_location": "inside_uk"},
    )

    assert match is not None
    assert match.rule.id == "family_partner_parent_child_inside_uk"
    assert match.rule.amount == "GBP 1,407"


def test_fee_rule_service_matches_standard_visitor_fee():
    match = FeeRuleService().match(
        category="tourist-short-stay-visas",
        intent="fees",
        facts={"fee_kind": "application_fee"},
    )

    assert match is not None
    assert match.rule.id == "standard_visitor_6_month_fee"
    assert match.rule.amount == "GBP 135"


def test_fee_rule_service_matches_student_fee():
    match = FeeRuleService().match(
        category="student-visas",
        intent="fees",
        facts={"fee_kind": "application_fee"},
    )

    assert match is not None
    assert match.rule.id == "student_visa_application_fee"
    assert match.rule.amount == "GBP 558"


def test_fee_rule_service_does_not_match_student_ihs_to_application_fee():
    match = FeeRuleService().match(
        category="student-visas",
        intent="fees",
        facts={"fee_kind": "health_surcharge"},
    )

    assert match is None
