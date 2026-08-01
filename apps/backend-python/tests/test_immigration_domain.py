from app.domain.immigration.categories import (
    GOVUK_TOPICS,
    detect_category,
    detect_intent,
    detect_topic,
    missing_required_facts,
    retrieval_namespace_for_topic,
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


def test_topic_terminology_aliases_match_govuk_topics():
    question = "What documents do I need for a Student visa?"

    assert len(GOVUK_TOPICS) == 12
    assert detect_topic(question) == "student-visas"
    assert detect_category(question) == detect_topic(question)
    assert retrieval_namespace_for_topic("work-visas") == "work-visas"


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


def test_student_documents_negated_standard_visitor_routes_to_student():
    question = "I need documents for a Student visa with a CAS, not a Standard Visitor visa."

    assert detect_category(question) == "student-visas"


def test_skilled_worker_ilr_question_routes_to_settlement():
    question = "When can a Skilled Worker apply for ILR?"

    assert detect_category(question) == "settle-in-the-uk"


def test_eu_settlement_scheme_routes_to_eu_topic_not_generic_settlement():
    question = "Can I still make a late application to the EU Settlement Scheme?"

    assert detect_category(question) == "eu-eea-swiss"


def test_recreational_course_without_student_visa_routes_to_visitor():
    question = "Can I take a short recreational course without applying for a Student visa?"

    assert detect_category(question) == "tourist-short-stay-visas"


def test_student_dependant_question_routes_to_student_not_family():
    question = "Can I bring my child as a Student dependant?"

    assert detect_category(question) == "student-visas"


def test_general_rule_questions_do_not_force_case_clarification():
    cases = [
        ("What is the family visa income requirement for a partner?", "family-visas"),
        ("Can my fiance apply for a family visa from outside the UK?", "family-visas"),
        ("What is the Skilled Worker salary threshold?", "work-visas"),
        ("Can I apply for Global Talent without a sponsor?", "work-visas"),
        ("Can I bring my child as a Student dependant?", "student-visas"),
    ]

    for question, category in cases:
        assert missing_required_facts(question, category) == []


def test_route_specific_failure_queries_detect_expected_categories():
    cases = {
        "How do I claim asylum in the UK?": "asylum",
        "Can I ask for an administrative review after a Student visa refusal?": "immigration-appeals",
        "How long do I have to appeal a visa refusal decision letter?": "immigration-appeals",
        "Can I bring my child to the UK under a Ukraine scheme?": "ukrainian-nationals",
        "Can I apply for the Graduate visa outside the UK?": "work-visas",
        "How do I prove my right to rent?": "what-you-need-to-do",
        "How much is the IHS for my visa application?": "what-you-need-to-do",
        "Can a Ukrainian national apply to come to the UK under Homes for Ukraine?": "ukrainian-nationals",
        "What documents should I have ready at UK border control?": "arriving-in-the-uk",
        "Can I appeal if my UK visa application was refused?": "immigration-appeals",
    }

    for question, expected_category in cases.items():
        assert detect_category(question) == expected_category
