from app.core.agent_v2.policies.constrained_fact import ConstrainedFactPolicy
from app.schemas.citation import Citation


NUMBER_CONTRACT = "Response output contract: Return exactly one numeric value and nothing else."
BOOLEAN_CONTRACT = 'Response output contract: Return exactly "Yes" or "No" and nothing else.'
CHOICE_CONTRACT = "Response output contract: Return exactly one option label and nothing else."


def citation(*, source_id: str, title: str, url: str, snippet: str, section: str = "") -> Citation:
    return Citation(
        source_id=source_id,
        title=title,
        url=url,
        section_title=section,
        snippet=snippet,
        score=1.0,
    )


def test_extracts_doctoral_duration_instead_of_adjacent_generic_values():
    match = ConstrainedFactPolicy().extract(
        question="How many years does the Graduate visa last for a PhD or other doctoral qualification?",
        system_prompt=NUMBER_CONTRACT,
        citations=[
            citation(
                source_id="graduate",
                title="Graduate visa Overview",
                url="https://www.gov.uk/graduate-visa",
                section="How long you can stay",
                snippet=(
                    "A Graduate visa lasts for 2 years if you apply before the change. "
                    "It lasts for 18 months after the change. "
                    "If you have a PhD or other doctoral qualification, it will last for 3 years."
                ),
            )
        ],
    )

    assert match is not None
    assert match.draft.answer == "3"
    assert match.draft.claim_to_citation_ids == {"constrained_fact": ["graduate"]}


def test_extracts_bno_settlement_period_not_available_visa_lengths():
    match = ConstrainedFactPolicy().extract(
        question="After how many years living in the UK on the BNO route can a person apply to live permanently?",
        system_prompt=NUMBER_CONTRACT,
        citations=[
            citation(
                source_id="bno",
                title="British National (Overseas) visa Overview",
                url="https://www.gov.uk/british-national-overseas-bno-visa",
                snippet=(
                    "You can apply to stay for either:\n- 2 years and 6 months\n- 5 years\n"
                    "After you have lived in the UK for 5 years, you can apply to live permanently."
                ),
            )
        ],
    )

    assert match is not None
    assert match.draft.answer == "5"


def test_initial_upe_penalizes_further_extension_sentence():
    match = ConstrainedFactPolicy().extract(
        question="How many months of permission does an initial Ukraine Permission Extension grant provide?",
        system_prompt=NUMBER_CONTRACT,
        citations=[
            citation(
                source_id="upe",
                title="Applying to the Ukraine Permission Extension scheme",
                url="https://www.gov.uk/guidance/applying-to-the-ukraine-permission-extension-scheme",
                snippet=(
                    "If you are living in the UK with existing permission on a Ukraine scheme, you may apply "
                    "for the Ukraine Permission Extension scheme to continue living in the UK for 18 months. "
                    "If your initial period of UPE permission is coming to an end, you may apply for a further "
                    "24-month extension."
                ),
            )
        ],
    )

    assert match is not None
    assert match.draft.answer == "18"


def test_further_upe_selects_further_extension_not_initial_period():
    match = ConstrainedFactPolicy().extract(
        question="How many months can a further Ukraine Permission Extension provide after the initial period?",
        system_prompt=NUMBER_CONTRACT,
        citations=[
            citation(
                source_id="upe",
                title="Applying to the Ukraine Permission Extension scheme",
                url="https://www.gov.uk/guidance/applying-to-the-ukraine-permission-extension-scheme",
                snippet=(
                    "The UPE scheme lets eligible people continue living in the UK for 18 months. "
                    "After the initial period, they may apply for a further 24-month extension."
                ),
            )
        ],
    )

    assert match is not None
    assert match.draft.answer == "24"


def test_extracts_explicit_outside_uk_asylum_prohibition():
    match = ConstrainedFactPolicy().extract(
        question="Can refused-asylum further-submission evidence be submitted from outside the UK?",
        system_prompt=BOOLEAN_CONTRACT,
        citations=[
            citation(
                source_id="asylum",
                title="Submit new evidence to support your asylum claim",
                url="https://www.gov.uk/submit-new-evidence-asylum-claim",
                snippet="You cannot submit new evidence from outside the UK.",
            )
        ],
    )

    assert match is not None
    assert match.draft.answer == "No"


def test_extracts_affirmative_free_nhs_answer_from_exact_evidence():
    match = ConstrainedFactPolicy().extract(
        question="Does GOV.UK say free NHS healthcare may be available with asylum support?",
        system_prompt=BOOLEAN_CONTRACT,
        citations=[
            citation(
                source_id="asylum-support",
                title="Asylum support What you'll get",
                url="https://www.gov.uk/asylum-support/what-youll-get",
                snippet="You may get free National Health Service (NHS) healthcare.",
            )
        ],
    )

    assert match is not None
    assert match.draft.answer == "Yes"


def test_extracts_transit_answer_from_instead_of_rule():
    match = ConstrainedFactPolicy().extract(
        question="Is a Visitor in Transit visa sufficient when the planned UK stay is more than 48 hours?",
        system_prompt=BOOLEAN_CONTRACT,
        citations=[
            citation(
                source_id="transit",
                title="Visa to pass through the UK in transit Overview",
                url="https://www.gov.uk/transit-visa",
                snippet=(
                    "You will need to apply for a Standard Visitor visa instead of a Visitor in Transit visa "
                    "if you need to stay more than 48 hours in the UK."
                ),
            )
        ],
    )

    assert match is not None
    assert match.draft.answer == "No"


def test_does_not_use_retained_frontier_worker_duration_for_general_question():
    match = ConstrainedFactPolicy().extract(
        question="How many years does a Frontier Worker permit normally last?",
        system_prompt=NUMBER_CONTRACT,
        citations=[
            citation(
                source_id="retained",
                title="Frontier Worker permit",
                url="https://www.gov.uk/frontier-worker-permit",
                snippet="If you have retained worker status, your permit will last for 2 years.",
            )
        ],
    )

    assert match is None


def test_selects_standard_frontier_worker_value_from_conditional_sentence():
    match = ConstrainedFactPolicy().extract(
        question="How many years does a standard Frontier Worker permit last?",
        system_prompt=NUMBER_CONTRACT,
        citations=[
            citation(
                source_id="frontier",
                title="Frontier Worker permit After you've applied",
                url="https://www.gov.uk/frontier-worker-permit/after-youve-applied",
                snippet="Your permit will last for 5 years, or 2 years if you apply with retained status.",
            )
        ],
    )

    assert match is not None
    assert match.draft.answer == "5"


def test_maps_evidence_bounded_frontier_worker_value_to_choice_label():
    match = ConstrainedFactPolicy().extract(
        question=(
            "How many years does a standard Frontier Worker permit last?\n\n"
            "Choose one option.\nA. 5\nB. 2\nC. 3\nD. 10"
        ),
        system_prompt=CHOICE_CONTRACT,
        citations=[
            citation(
                source_id="frontier",
                title="Frontier Worker permit After you've applied",
                url="https://www.gov.uk/frontier-worker-permit/after-youve-applied",
                snippet="Your permit will last for 5 years, or 2 years if you apply with retained status.",
            )
        ],
    )

    assert match is not None
    assert match.draft.answer == "A"


def test_parent_route_question_does_not_extract_euss_child_residence():
    match = ConstrainedFactPolicy().extract(
        question=(
            "For an in-country parent-route application, how many years of continuous UK residence can "
            "satisfy the stated child-residence condition?"
        ),
        system_prompt=NUMBER_CONTRACT,
        citations=[
            citation(
                source_id="euss",
                title="Apply to the EU Settlement Scheme Applying for your child",
                url="https://www.gov.uk/settled-status-eu-citizens-families/apply-settled-status-for-child",
                snippet="Your child can get settled status after 5 years continuous residence.",
            )
        ],
    )

    assert match is None


def test_extracts_parent_route_residence_only_from_parent_route_source():
    match = ConstrainedFactPolicy().extract(
        question=(
            "For an in-country parent-route application, how many years of continuous UK residence can "
            "satisfy the stated child-residence condition?"
        ),
        system_prompt=NUMBER_CONTRACT,
        citations=[
            citation(
                source_id="parent",
                title="Family visas: apply, extend or switch Apply as a parent",
                url="https://www.gov.uk/uk-family-visa/parent",
                snippet=(
                    "If you are applying in the UK, your child must have lived in the UK for 7 years "
                    "continuously and it would not be reasonable for them to leave."
                ),
            )
        ],
    )

    assert match is not None
    assert match.draft.answer == "7"


def test_maps_parent_route_residence_to_choice_label():
    match = ConstrainedFactPolicy().extract(
        question=(
            "For an in-country parent-route application, how many years of continuous UK residence can "
            "satisfy the child-residence condition?\n\n"
            "Choose one option.\nA. 5\nB. 7\nC. 10\nD. 14"
        ),
        system_prompt=CHOICE_CONTRACT,
        citations=[
            citation(
                source_id="parent",
                title="Family visas: apply, extend or switch Apply as a parent",
                url="https://www.gov.uk/uk-family-visa/parent",
                snippet="If you are applying in the UK, your child must have lived in the UK for 7 years continuously.",
            )
        ],
    )

    assert match is not None
    assert match.draft.answer == "B"


def test_maps_outside_uk_appeal_deadline_to_choice_label():
    match = ConstrainedFactPolicy().extract(
        question=(
            "Within how many days must a person outside the UK ask for permission to appeal?\n\n"
            "Choose one option.\nA. 14\nB. 21\nC. 28\nD. 30"
        ),
        system_prompt=CHOICE_CONTRACT,
        citations=[
            citation(
                source_id="appeal",
                title="Upper Tribunal immigration and asylum chamber",
                url="https://www.gov.uk/upper-tribunal-immigration-asylum/how-to-appeal",
                snippet="If you are outside the UK, you have 28 days after the date on the decision to ask for permission to appeal.",
            )
        ],
    )

    assert match is not None
    assert match.draft.answer == "C"


def test_maps_waiting_name_change_prohibition_to_choice_label():
    match = ConstrainedFactPolicy().extract(
        question=(
            "Can a person change their name in their UKVI account while waiting for a visa decision?\n\n"
            "Choose one option.\nA. Yes\nB. No\nC. It depends\nD. Not stated"
        ),
        system_prompt=CHOICE_CONTRACT,
        citations=[
            citation(
                source_id="ukvi",
                title="Update your details in your UKVI account",
                url="https://www.gov.uk/evisa/update-ukvi-account",
                snippet=(
                    "You cannot change your name or your passport or travel document if you’re waiting "
                    "for a visa application decision."
                ),
            )
        ],
    )

    assert match is not None
    assert match.draft.answer == "B"


def test_choice_respects_inside_outside_heading_context():
    match = ConstrainedFactPolicy().extract(
        question=(
            "How many months before a course can a Student visa application be made from outside the UK?\n\n"
            "Choose one option.\nA. 3\nB. 12\nC. 6\nD. 18"
        ),
        system_prompt=CHOICE_CONTRACT,
        citations=[
            citation(
                source_id="inside",
                title="Student visa Overview",
                url="https://www.gov.uk/student-visa",
                snippet="## Applying from inside the UK\nThe earliest you can apply is 3 months before your course starts.",
            ),
            citation(
                source_id="outside",
                title="Student visa Overview",
                url="https://www.gov.uk/student-visa",
                snippet="## Applying from outside the UK\nThe earliest you can apply is 6 months before your course starts.",
            ),
        ],
    )

    assert match is not None
    assert match.draft.answer == "C"
    assert match.source_id == "outside"


def test_selects_child_student_minimum_and_maximum_from_explicit_age_range():
    evidence = [
        citation(
            source_id="child-student",
            title="Child Student visa Eligibility",
            url="https://www.gov.uk/child-study-visa",
            snippet="You can apply for a Child Student visa if you are aged between 4 and 17.",
        )
    ]
    policy = ConstrainedFactPolicy()

    minimum = policy.extract(
        question="What is the minimum age for the Child Student route?",
        system_prompt=NUMBER_CONTRACT,
        citations=evidence,
    )
    maximum = policy.extract(
        question="What is the maximum age for the Child Student route?",
        system_prompt=NUMBER_CONTRACT,
        citations=evidence,
    )

    assert minimum is not None and minimum.draft.answer == "4"
    assert maximum is not None and maximum.draft.answer == "17"
