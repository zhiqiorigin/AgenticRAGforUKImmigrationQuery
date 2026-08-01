from app.core.agent_v2.contracts import DraftAnswer
from app.core.agent_v2.policies.constrained_output import ConstrainedOutputPolicy


NUMBER_CONTRACT = (
    "Response output contract: Return exactly one numeric value and nothing else. "
    "Do not include units, explanation, or citations."
)
BOOLEAN_CONTRACT = 'Response output contract: Return exactly "Yes" or "No" and nothing else.'
CHOICE_CONTRACT = "Response output contract: Return exactly one option label and nothing else."


def apply(answer: str, *, question: str, system_prompt: str | None) -> tuple[DraftAnswer, bool]:
    return ConstrainedOutputPolicy().apply(
        draft=DraftAnswer(answer_type="direct", answer=answer),
        question=question,
        system_prompt=system_prompt,
    )


def test_constrained_number_uses_only_the_direct_first_statement():
    draft, applied = apply(
        "24 months. Applications can be made within 90 days of expiry.",
        question="How many months are granted? Reply with one number only.",
        system_prompt=NUMBER_CONTRACT,
    )

    assert applied is True
    assert draft.answer == "24"
    assert "constrained_output_contract_applied" in draft.warnings


def test_constrained_number_normalizes_currency_and_commas():
    draft, applied = apply(
        "£29,000\nA different transitional threshold may apply.",
        question="What is the amount? Reply with one number only.",
        system_prompt=NUMBER_CONTRACT,
    )

    assert applied is True
    assert draft.answer == "29000"


def test_constrained_fee_prefers_currency_amount_over_duration():
    draft, applied = apply(
        "A Standard Visitor visa costs £135 for up to 6 months.",
        question="What is the fee in pounds for up to 6 months? Reply with one number only.",
        system_prompt=NUMBER_CONTRACT,
    )

    assert applied is True
    assert draft.answer == "135"


def test_constrained_number_does_not_guess_between_first_statement_values():
    draft, applied = apply(
        "The period is either 2 years or 5 years, depending on the route.",
        question="How many years? Reply with one number only.",
        system_prompt=NUMBER_CONTRACT,
    )

    assert applied is False
    assert draft.answer.startswith("The period is either")


def test_constrained_boolean_normalizes_explicit_answer():
    draft, applied = apply(
        "No. A visitor cannot normally work for a UK company.",
        question="Can a visitor normally work? Reply Yes or No only.",
        system_prompt=BOOLEAN_CONTRACT,
    )

    assert applied is True
    assert draft.answer == "No"


def test_constrained_boolean_handles_direct_free_to_apply_statement():
    draft, applied = apply(
        "It is free to apply.",
        question="Is it free to apply? Reply Yes or No only.",
        system_prompt=BOOLEAN_CONTRACT,
    )

    assert applied is True
    assert draft.answer == "Yes"


def test_normal_answer_is_unchanged_without_a_contract():
    draft, applied = apply(
        "The application usually takes 3 weeks.",
        question="How long does the application take?",
        system_prompt=None,
    )

    assert applied is False
    assert draft.answer == "The application usually takes 3 weeks."


def test_refusal_is_never_converted_into_a_constrained_answer():
    policy = ConstrainedOutputPolicy()
    original = DraftAnswer(answer_type="refusal", answer="I cannot answer from the available guidance.")

    draft, applied = policy.apply(
        draft=original,
        question="How many months? Reply with one number only.",
        system_prompt=NUMBER_CONTRACT,
    )

    assert applied is False
    assert draft == original


def test_constrained_choice_overrides_wrong_leading_label_with_unique_value():
    draft, applied = apply(
        "A.\nYou'll usually get a decision within 8 weeks if you're inside the UK.",
        question=(
            "How many weeks does a Skilled Worker decision take inside the UK?\n\n"
            "Choose one option.\nA. 3\nB. 8\nC. 6\nD. 12"
        ),
        system_prompt=CHOICE_CONTRACT,
    )

    assert applied is True
    assert draft.answer == "B"


def test_constrained_choice_maps_affirmative_prose_to_yes_option():
    draft, applied = apply(
        "A.\nYou can add or change a nationality in your UKVI account.",
        question=(
            "Can a person add or change a nationality in their UKVI account?\n\n"
            "Choose one option.\nA. No\nB. It depends\nC. Yes\nD. Not stated"
        ),
        system_prompt=CHOICE_CONTRACT,
    )

    assert applied is True
    assert draft.answer == "C"


def test_constrained_choice_maps_no_fee_statement_to_no_option():
    draft, applied = apply(
        "There is no fee to appeal to the tribunal.",
        question=(
            "Is there a fee to appeal?\n\n"
            "Choose one option.\nA. Yes\nB. It depends\nC. Not stated\nD. No"
        ),
        system_prompt=CHOICE_CONTRACT,
    )

    assert applied is True
    assert draft.answer == "D"


def test_constrained_choice_understands_required_offer_before_applying_as_no():
    draft, applied = apply(
        "You must have a confirmed job offer before you apply.",
        question=(
            "Can a Skilled Worker visa be applied for before there is a confirmed offer?\n\n"
            "Choose one option.\nA. No\nB. Yes\nC. It depends\nD. Not stated"
        ),
        system_prompt=CHOICE_CONTRACT,
    )

    assert applied is True
    assert draft.answer == "A"


def test_constrained_choice_understands_instead_of_as_not_sufficient():
    draft, applied = apply(
        "A.\nYou'll need a Standard Visitor visa instead of a Visitor in Transit visa for more than 48 hours.",
        question=(
            "Is a Visitor in Transit visa sufficient for more than 48 hours?\n\n"
            "Choose one option.\nA. No\nB. Yes\nC. It depends\nD. Not stated"
        ),
        system_prompt=CHOICE_CONTRACT,
    )

    assert applied is True
    assert draft.answer == "A"


def test_constrained_choice_ignores_incidental_negation_in_condition():
    draft, applied = apply(
        "B.\nA tenant must prove their right to rent before renting in England if they are not British or Irish.",
        question=(
            "Must a tenant prove their right to rent before renting in England?\n\n"
            "Choose one option.\nA. Yes\nB. No\nC. It depends\nD. Not stated"
        ),
        system_prompt=CHOICE_CONTRACT,
    )

    assert applied is True
    assert draft.answer == "A"


def test_constrained_choice_uses_most_question_relevant_sentence():
    draft, applied = apply(
        (
            "A.\nYou can use eligible documents to prove your right to work. "
            "Your employer cannot reject your application because you used an eligible immigration document."
        ),
        question=(
            "Can an employer reject an application because an eligible immigration document was used?\n\n"
            "Choose one option.\nA. Yes\nB. It depends\nC. No\nD. Not stated"
        ),
        system_prompt=CHOICE_CONTRACT,
    )

    assert applied is True
    assert draft.answer == "C"


def test_constrained_choice_reads_no_fee_after_markdown_heading():
    draft, applied = apply(
        "## Fees\n\nThere is no fee to appeal to the tribunal.",
        question=(
            "Is there a fee to appeal?\n\n"
            "Choose one option.\nA. Yes\nB. It depends\nC. Not stated\nD. No"
        ),
        system_prompt=CHOICE_CONTRACT,
    )

    assert applied is True
    assert draft.answer == "D"


def test_constrained_choice_maps_free_to_apply_to_yes_option():
    draft, applied = apply(
        "It’s free to apply.",
        question=(
            "Is it free to apply?\n\n"
            "Choose one option.\nA. No\nB. Yes\nC. It depends\nD. Not stated"
        ),
        system_prompt=CHOICE_CONTRACT,
    )

    assert applied is True
    assert draft.answer == "B"


def test_constrained_choice_finds_explicit_label_below_direct_answer_heading():
    draft, applied = apply(
        "The direct answer is:\nC. Yes\nYou must provide a statement explaining the mistake.",
        question=(
            "Must the appellant provide a statement explaining the mistake?\n\n"
            "Choose one option.\nA. No\nB. It depends\nC. Yes\nD. Not stated"
        ),
        system_prompt=CHOICE_CONTRACT,
    )

    assert applied is True
    assert draft.answer == "C"


def test_constrained_choice_uses_early_standalone_numeric_value():
    draft, applied = apply(
        (
            "For how many months must the applicant show funds?\n\n"
            "6 months.\n\nThe exception applies after living in the UK for 12 months."
        ),
        question=(
            "For how many months must the applicant show funds?\n\n"
            "Choose one option.\nA. 3\nB. 6\nC. 12\nD. 18"
        ),
        system_prompt=CHOICE_CONTRACT,
    )

    assert applied is True
    assert draft.answer == "B"
