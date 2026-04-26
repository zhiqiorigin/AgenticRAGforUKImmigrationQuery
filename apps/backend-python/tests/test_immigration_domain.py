from app.domain.immigration.categories import (
    detect_category,
    detect_intent,
    missing_required_facts,
    vector_namespace_for_category,
)


def test_detects_family_fee_question_needs_location():
    question = "How much does a family visa cost?"

    assert detect_category(question) == "family-visas"
    assert detect_intent(question) == "fees"
    assert missing_required_facts(question, "family-visas") == [
        "What is your relationship to the person you want to join in the UK?",
        "Are you applying from inside or outside the UK?",
    ]


def test_vector_namespace_matches_supported_category_slug():
    assert vector_namespace_for_category("family-visas") == "family-visas"
    assert vector_namespace_for_category("work-visas") == "work-visas"
    assert vector_namespace_for_category(None) is None
    assert vector_namespace_for_category("unknown") is None


def test_family_spouse_question_with_location_can_retrieve():
    question = "I want to join my spouse from outside the UK. How much does a family visa cost?"

    assert missing_required_facts(question, "family-visas") == []


def test_skilled_worker_eligibility_needs_job_offer():
    question = "Can I apply for a Skilled Worker visa?"

    assert detect_category(question) == "work-visas"
    assert missing_required_facts(question, "work-visas")[0] == (
        "Do you already have a job offer from a UK licensed sponsor?"
    )


def test_student_documents_with_cas_does_not_clarify():
    question = "I have a CAS from my university. What documents do I need for a Student visa?"

    assert detect_category(question) == "student-visas"
    assert detect_intent(question) == "documents"
    assert missing_required_facts(question, "student-visas") == []


def test_visitor_holiday_question_does_not_clarify():
    question = "Can I visit the UK for a holiday to see family?"

    assert detect_category(question) == "tourist-short-stay-visas"
    assert missing_required_facts(question, "tourist-short-stay-visas") == []
