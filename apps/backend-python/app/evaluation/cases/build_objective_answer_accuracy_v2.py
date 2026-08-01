"""Build the frozen, topic-balanced O1 v2 objective-answer dataset.

The first 21 records retain reviewed O1 v1 cases.  New records are declared
below with an explicit GOV.UK source sentence so the generated JSONL remains
auditable and machine-scorable.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path


HERE = Path(__file__).resolve().parent
V1_PATH = HERE / "govukObjectiveAnswerAccuracySet_v1.jsonl"
V2_PATH = HERE / "govukObjectiveAnswerAccuracySet_v2.jsonl"
SOURCE_ACCESSED_AT = "2026-07-19"

RETAINED_V1_IDS = {
    "objective_001_standard_visitor_stay_months",
    "objective_002_standard_visitor_fee",
    "objective_003_standard_visitor_earliest_months",
    "objective_004_visitor_uk_company_work",
    "objective_005_eta_children",
    "objective_006_visitor_transit_hours",
    "objective_007_transit_over_48",
    "objective_008_skilled_worker_outside_weeks",
    "objective_009_skilled_worker_inside_weeks",
    "objective_010_global_talent_stay_years",
    "objective_011_global_talent_earliest_settlement_years",
    "objective_012_student_outside_apply_months",
    "objective_014_graduate_before_2027_years",
    "objective_015_graduate_doctoral_years",
    "objective_016_child_student_min_age",
    "objective_017_child_student_max_age",
    "objective_018_child_student_term_hours",
    "objective_019_fiance_work_before_marriage",
    "objective_020_partner_income_pounds",
    "objective_021_expired_passport_right_to_work",
    "objective_022_family_visa_duration_threshold",
}


def new_case(
    case_id: str,
    question: str,
    category: str,
    answer_type: str,
    gold_answer: str,
    url: str,
    title: str,
    snippet: str,
    *,
    acceptable_answers: tuple[str, ...] = (),
    notes: str = "Objective value is stated directly in the cited GOV.UK snapshot.",
) -> dict:
    return {
        "id": case_id,
        "question": question,
        "category": category,
        "intent": "objective_fact",
        "acceptable_answer_type": "direct_answer",
        "objective_answer_type": answer_type,
        "gold_answer": gold_answer,
        "acceptable_answers": list(acceptable_answers),
        "options": {},
        "gold_sources": [
            {"url": url, "title": title, "supporting_snippet": snippet}
        ],
        "source_accessed_at": SOURCE_ACCESSED_AT,
        "notes": notes,
    }


NEW_CASES = [
    # Travelling to the UK (customs and border facts)
    new_case("objective_023_gb_cash_declaration_pounds", "At what amount in pounds must cash carried between Great Britain and a country outside the UK be declared to UK customs? Reply with one number only.", "arriving-in-the-uk", "number", "10000", "https://www.gov.uk/bringing-cash-into-uk", "Take cash in and out of the UK", "You must declare cash of £10,000 or more to UK customs if you’re carrying it between Great Britain (England, Scotland and Wales) and a country outside the UK."),
    new_case("objective_024_cash_declaration_earliest_hours", "How many hours before travel is the earliest a Great Britain cash declaration can be made? Reply with one number only.", "arriving-in-the-uk", "number", "72", "https://www.gov.uk/bringing-cash-into-uk", "Take cash in and out of the UK", "The earliest you can make a declaration is 72 hours before you plan to travel."),
    new_case("objective_025_customs_beer_litres", "What is the duty-free personal allowance for beer when arriving in Great Britain, in litres? Reply with one number only.", "arriving-in-the-uk", "number", "42", "https://www.gov.uk/government/publications/travelling-to-the-uk/travelling-to-the-uk", "UK customs information: England, Scotland and Wales", "In addition, you may also bring back 42 litres of beer and 18 litres of still wine."),
    new_case("objective_026_customs_still_wine_litres", "What is the duty-free personal allowance for still wine when arriving in Great Britain, in litres? Reply with one number only.", "arriving-in-the-uk", "number", "18", "https://www.gov.uk/government/publications/travelling-to-the-uk/travelling-to-the-uk", "UK customs information: England, Scotland and Wales", "In addition, you may also bring back 42 litres of beer and 18 litres of still wine."),
    new_case("objective_027_customs_cigarettes", "How many cigarettes are in the duty-free tobacco allowance when arriving in Great Britain? Reply with one number only.", "arriving-in-the-uk", "number", "200", "https://www.gov.uk/government/publications/travelling-to-the-uk/travelling-to-the-uk", "UK customs information: England, Scotland and Wales", "200 cigarettes, or 100 cigarillos, or 50 cigars, or 250g of tobacco (including shisha tobacco) or 200 sticks of tobacco for heating."),
    new_case("objective_028_customs_other_goods_pounds", "What is the usual duty-free value allowance in pounds for other goods brought into Great Britain by most travellers? Reply with one number only.", "arriving-in-the-uk", "number", "390", "https://www.gov.uk/government/publications/travelling-to-the-uk/travelling-to-the-uk", "UK customs information: England, Scotland and Wales", "Most travellers can bring other goods into the UK worth up to £390 without paying duty and/or tax in the UK."),

    # Seek protection or asylum
    new_case("objective_029_asylum_false_information_prison_years", "What is the maximum number of years in prison stated for giving false information on an asylum application? Reply with one number only.", "asylum", "number", "2", "https://www.gov.uk/claim-asylum", "Claim asylum in the UK: Overview", "You can get up to 2 years in prison or have to leave the UK if you give false information on your application."),
    new_case("objective_030_asylum_dependant_children", "Can children under 18 who are with the applicant in the UK be included as dependants on an asylum application? Reply Yes or No only.", "asylum", "boolean", "yes", "https://www.gov.uk/claim-asylum/your-partner-and-children", "Claim asylum in the UK: Your partner and children", "You can include your partner and your children under 18 as ‘dependants’ on your asylum application if they’re with you in the UK."),
    new_case("objective_031_asylum_children_free_school", "Does GOV.UK asylum-support guidance say the applicant's children can attend a free state school? Reply Yes or No only.", "asylum", "boolean", "yes", "https://www.gov.uk/asylum-support", "Asylum support: Overview", "This also means your children will go to a free state school and you may get free healthcare from the National Health Service (NHS)."),
    new_case("objective_032_asylum_free_nhs_possible", "Does GOV.UK say free NHS healthcare may be available with asylum support? Reply Yes or No only.", "asylum", "boolean", "yes", "https://www.gov.uk/asylum-support", "Asylum support: Overview", "This also means your children will go to a free state school and you may get free healthcare from the National Health Service (NHS)."),
    new_case("objective_033_asylum_evidence_outside_uk", "Can refused-asylum further-submission evidence be submitted from outside the UK? Reply Yes or No only.", "asylum", "boolean", "no", "https://www.gov.uk/submit-new-evidence-asylum-claim", "Submit new evidence to support your asylum claim", "You cannot submit new evidence from outside the UK."),
    new_case("objective_034_asylum_work_usually_allowed", "Is an asylum claimant usually allowed to work while the claim is being considered? Reply Yes or No only.", "asylum", "boolean", "no", "https://www.gov.uk/claim-asylum", "Claim asylum in the UK: Overview", "You will not usually be allowed to work while your asylum claim is being considered."),

    # Commonwealth citizens and British nationals (overseas)
    new_case("objective_035_bno_minimum_age", "What is the minimum age for the main BNO visa applicant described by GOV.UK? Reply with one number only.", "commonwealth-british-nationals-overseas", "number", "18", "https://www.gov.uk/british-national-overseas-bno-visa", "British National (Overseas) visa: Overview", "You can apply for a BNO visa if you’re 18 or older."),
    new_case("objective_036_bno_settlement_years", "After how many years living in the UK on the BNO route can a person apply to live permanently in the UK? Reply with one number only.", "commonwealth-british-nationals-overseas", "number", "5", "https://www.gov.uk/british-national-overseas-bno-visa", "British National (Overseas) visa: Overview", "After you’ve lived in the UK for 5 years, you can apply to live in the UK permanently."),
    new_case("objective_037_bno_professional_sportsperson", "Can a BNO visa holder work as a professional sportsperson or sports coach? Reply Yes or No only.", "commonwealth-british-nationals-overseas", "boolean", "no", "https://www.gov.uk/british-national-overseas-bno-visa", "British National (Overseas) visa: Overview", "You can work, except you cannot work as a professional sportsperson or sports coach."),
    new_case("objective_038_bno_study", "Can a BNO visa holder study in the UK? Reply Yes or No only.", "commonwealth-british-nationals-overseas", "boolean", "yes", "https://www.gov.uk/british-national-overseas-bno-visa", "British National (Overseas) visa: Overview", "You can study, including at school, college or university."),
    new_case("objective_039_ancestry_earliest_months", "How many months before travel is the earliest a UK Ancestry visa application can be made? Reply with one number only.", "commonwealth-british-nationals-overseas", "number", "3", "https://www.gov.uk/ancestry-visa", "UK Ancestry visa: Overview", "The earliest you can apply is 3 months before you travel."),
    new_case("objective_040_ancestry_stay_years", "For how many years can a person stay in the UK on a UK Ancestry visa? Reply with one number only.", "commonwealth-british-nationals-overseas", "number", "5", "https://www.gov.uk/ancestry-visa", "UK Ancestry visa: Overview", "You can stay in the UK for 5 years on this visa."),

    # EU, EEA and Swiss citizens
    new_case("objective_041_euss_family_permit_months", "For up to how many months does an EU Settlement Scheme family permit let a person come to the UK? Reply with one number only.", "eu-eea-swiss", "number", "6", "https://www.gov.uk/family-permit", "EU Settlement Scheme family permit: Overview", "It lets you come to the UK for up to 6 months."),
    new_case("objective_042_euss_family_permit_work", "Can an EU Settlement Scheme family permit holder work before the permit expires? Reply Yes or No only.", "eu-eea-swiss", "boolean", "yes", "https://www.gov.uk/family-permit", "EU Settlement Scheme family permit: Overview", "You can work and study, and come and go as many times as you want before the permit expires."),
    new_case("objective_043_euss_family_permit_study", "Can an EU Settlement Scheme family permit holder study before the permit expires? Reply Yes or No only.", "eu-eea-swiss", "boolean", "yes", "https://www.gov.uk/family-permit", "EU Settlement Scheme family permit: Overview", "You can work and study, and come and go as many times as you want before the permit expires."),
    new_case("objective_044_frontier_worker_permit_years", "How many years does a standard Frontier Worker permit last? Reply with one number only.", "eu-eea-swiss", "number", "5", "https://www.gov.uk/frontier-worker-permit/after-youve-applied", "Frontier Worker permit: After you've applied", "Your permit will last for 5 years, or 2 years if you apply with ‘retained’ status."),
    new_case("objective_045_frontier_retained_permit_years", "How many years does a Frontier Worker permit last when issued with retained status? Reply with one number only.", "eu-eea-swiss", "number", "2", "https://www.gov.uk/frontier-worker-permit/after-youve-applied", "Frontier Worker permit: After you've applied", "Your permit will last for 5 years, or 2 years if you apply with ‘retained’ status."),
    new_case("objective_046_presettled_extension_years", "By how many years is pre-settled status extended just before it is due to expire? Reply with one number only.", "eu-eea-swiss", "number", "5", "https://www.gov.uk/settled-status-eu-citizens-families/applying-for-settled-status", "Apply to the EU Settlement Scheme", "If you have pre-settled status already, it will be extended by 5 years just before it’s due to expire."),

    # Immigration appeals and status problems
    new_case("objective_047_admin_review_outside_days", "Within how many days must an administrative review be requested after an overseas visa decision? Reply with one number only.", "immigration-appeals", "number", "28", "https://www.gov.uk/ask-for-a-visa-administrative-review/if-youre-outside-the-uk", "Administrative review: If you're outside the UK", "If you want an administrative review, you must apply within 28 days of getting the decision."),
    new_case("objective_048_admin_review_inside_days", "Within how many days must an administrative review normally be requested after a decision received inside the UK? Reply with one number only.", "immigration-appeals", "number", "14", "https://www.gov.uk/ask-for-a-visa-administrative-review/if-youre-in-the-uk", "Administrative review: If you're in the UK", "You must apply for an administrative review within 14 days of getting the decision."),
    new_case("objective_049_admin_review_detained_days", "If the applicant was detained on the day of an in-country decision, within how many days must administrative review be requested? Reply with one number only.", "immigration-appeals", "number", "7", "https://www.gov.uk/ask-for-a-visa-administrative-review/if-youre-in-the-uk", "Administrative review: If you're in the UK", "If you were detained on the day you got your decision, you must apply within 7 days."),
    new_case("objective_050_upper_tribunal_inside_days", "Within how many days must a person inside the UK ask the First-tier Tribunal for permission to appeal to the Upper Tribunal? Reply with one number only.", "immigration-appeals", "number", "14", "https://www.gov.uk/upper-tribunal-immigration-asylum/how-to-appeal", "Appeal to the Upper Tribunal: How to appeal", "You’re inside the UK: 14 days after the date on the written reasons for the decision."),
    new_case("objective_051_upper_tribunal_outside_days", "Within how many days must a person outside the UK ask the First-tier Tribunal for permission to appeal to the Upper Tribunal? Reply with one number only.", "immigration-appeals", "number", "28", "https://www.gov.uk/upper-tribunal-immigration-asylum/how-to-appeal", "Appeal to the Upper Tribunal: How to appeal", "You’re outside the UK: 28 days after the date on the written reasons for the decision."),
    new_case("objective_052_upper_tribunal_appeal_fee", "Is there a fee to appeal to the Upper Tribunal in this immigration and asylum process? Reply Yes or No only.", "immigration-appeals", "boolean", "no", "https://www.gov.uk/upper-tribunal-immigration-asylum/how-to-appeal", "Appeal to the Upper Tribunal: How to appeal", "There is no fee to appeal to the tribunal."),

    # Ukrainians and their families
    new_case("objective_053_upe_initial_months", "How many months of permission does an initial Ukraine Permission Extension grant provide? Reply with one number only.", "ukrainian-nationals", "number", "18", "https://www.gov.uk/guidance/applying-to-the-ukraine-permission-extension-scheme", "Applying to the Ukraine Permission Extension scheme", "You may be eligible to apply for the Ukraine Permission Extension scheme to continue living in the UK for 18 months."),
    new_case("objective_054_upe_further_months", "How many months can a further Ukraine Permission Extension provide after the initial UPE period? Reply with one number only.", "ukrainian-nationals", "number", "24", "https://www.gov.uk/guidance/applying-to-the-ukraine-permission-extension-scheme", "Applying to the Ukraine Permission Extension scheme", "If your initial period of UPE permission is coming to an end, you may be eligible to apply for a further 24-month extension under the scheme."),
    new_case("objective_055_upe_application_window_days", "How many days before current Ukraine Scheme permission expires can an applicant apply to UPE? Reply with one number only.", "ukrainian-nationals", "number", "90", "https://www.gov.uk/guidance/applying-to-the-ukraine-permission-extension-scheme", "Applying to the Ukraine Permission Extension scheme", "You can now apply to the UPE scheme 90 days before your current Ukraine Scheme permission expires."),
    new_case("objective_056_upe_application_free", "Is it free to apply to the Ukraine Permission Extension scheme? Reply Yes or No only.", "ukrainian-nationals", "boolean", "yes", "https://www.gov.uk/guidance/applying-to-the-ukraine-permission-extension-scheme", "Applying to the Ukraine Permission Extension scheme", "It is free to apply."),
    new_case("objective_057_upe_child_birth_date", "Can a child born in the UK after 18 March 2022 to an eligible Ukrainian parent be included in a UPE application? Reply Yes or No only.", "ukrainian-nationals", "boolean", "yes", "https://www.gov.uk/guidance/applying-to-the-ukraine-permission-extension-scheme", "Applying to the Ukraine Permission Extension scheme", "You can apply to the UPE scheme for your child if they were born in the UK after 18 March 2022 to a Ukrainian national parent who holds permission to stay in the UK under the Ukraine Schemes."),
    new_case("objective_058_upe_child_nhs_months", "How many months after birth may NHS treatment charges apply to a UK-born child without valid immigration status? Reply with one number only.", "ukrainian-nationals", "number", "3", "https://www.gov.uk/guidance/applying-to-the-ukraine-permission-extension-scheme", "Applying to the Ukraine Permission Extension scheme", "NHS treatment charges may apply to your child without valid immigration status 3 months after their birth."),

    # Additional Family in the UK facts
    new_case("objective_059_partner_minimum_age", "What is the minimum age for both partners in a partner family visa application? Reply with one number only.", "family-visas", "number", "18", "https://www.gov.uk/uk-family-visa/partner-spouse", "Family visas: Apply as a partner or spouse", "To apply as a partner, you and your partner both need to be 18 or over."),
    new_case("objective_060_fiance_marry_within_months", "Within how many months of arriving must a fiancé-route applicant plan to marry or enter a civil partnership? Reply with one number only.", "family-visas", "number", "6", "https://www.gov.uk/uk-family-visa/partner-spouse", "Family visas: Apply as a partner or spouse", "You plan to marry or become civil partners within 6 months of arriving in the UK."),
    new_case("objective_061_parent_route_child_residence_years", "For an in-country parent-route application, how many years of continuous UK residence can satisfy the stated child-residence condition? Reply with one number only.", "family-visas", "number", "7", "https://www.gov.uk/uk-family-visa/parent", "Family visas: Apply as a parent", "If you’re applying in the UK, they must have lived in the UK for 7 years continuously and it would not be reasonable for them to leave."),

    # Additional Live permanently in the UK facts
    new_case("objective_062_citizenship_spouse_residence_years", "How many years must a spouse or civil partner of a British citizen normally have lived in the UK before applying for citizenship? Reply with one number only.", "settle-in-the-uk", "number", "3", "https://www.gov.uk/british-citizenship", "Check if you can become a British citizen", "To apply as the spouse or civil partner of a British citizen you must have lived in the UK for the last 3 years."),
    new_case("objective_063_citizenship_after_ilr_months", "How many months after getting ILR must a person usually wait before applying for British citizenship? Reply with one number only.", "settle-in-the-uk", "number", "12", "https://www.gov.uk/british-citizenship", "Check if you can become a British citizen", "To apply for citizenship with ILR you must usually have lived in the UK for 12 months after getting it."),
    new_case("objective_064_usual_ilr_years", "After how many years living in the UK can a person usually apply for ILR according to the cited citizenship overview? Reply with one number only.", "settle-in-the-uk", "number", "5", "https://www.gov.uk/british-citizenship", "Check if you can become a British citizen", "You can usually apply for ILR after you’ve lived in the UK for 5 years."),
    new_case("objective_065_irish_citizenship_residence_years", "How many years must an Irish citizen normally have lived in the UK before applying for British citizenship under this guidance? Reply with one number only.", "settle-in-the-uk", "number", "5", "https://www.gov.uk/british-citizenship", "Check if you can become a British citizen", "To apply for British citizenship as an Irish citizen you must have lived in the UK for 5 years."),
    new_case("objective_066_long_residence_ilr_years", "How many years of continuous lawful residence are required for the long-residence ILR route? Reply with one number only.", "settle-in-the-uk", "number", "10", "https://www.gov.uk/long-residence", "Indefinite leave to remain if you’ve been in the UK for 10 years", "You may be able to apply for indefinite leave to remain if you’ve been in the UK legally for 10 continuous years."),

    # Additional What you need to do facts
    new_case("objective_067_travel_share_code_days", "For how many days is an eVisa share code for travel valid? Reply with one number only.", "what-you-need-to-do", "number", "90", "https://www.gov.uk/evisa/travel-with-evisa", "eVisas: Travel with your eVisa", "A share code for travel is valid for 90 days so you can get it before you travel."),
    new_case("objective_068_eta_visit_months", "For up to how many months does an ETA allow an eligible person to travel to the UK? Reply with one number only.", "what-you-need-to-do", "number", "6", "https://www.gov.uk/evisa/travel-with-evisa", "eVisas: Travel with your eVisa", "An ETA allows people who do not need a visa to travel to the UK for up to 6 months."),
    new_case("objective_069_eta_valid_years", "For how many years does an ETA normally last, unless the linked passport expires sooner? Reply with one number only.", "what-you-need-to-do", "number", "2", "https://www.gov.uk/eta", "Get an electronic travel authorisation (ETA)", "An ETA lasts for 2 years. If your passport expires in less than 2 years, you’ll need to get a new ETA."),
    new_case("objective_070_eta_cost_pounds", "According to the cited GOV.UK snapshot, how much does an ETA cost in pounds? Reply with one number only.", "what-you-need-to-do", "number", "20", "https://www.gov.uk/eta", "Get an electronic travel authorisation (ETA)", "It costs £20 to apply.", notes="Snapshot-dependent value; revalidate immediately before the formal run."),

    # Additional Work in the UK facts
    new_case("objective_071_skilled_worker_stay_years", "For up to how many years can a Skilled Worker visa last before extension? Reply with one number only.", "work-visas", "number", "5", "https://www.gov.uk/skilled-worker-visa", "Skilled Worker visa: Overview", "Your visa can last for up to 5 years before you need to extend it."),
    new_case("objective_072_seasonal_worker_horticulture_months", "For up to how many months can a Seasonal Worker stay for horticulture work? Reply with one number only.", "work-visas", "number", "6", "https://www.gov.uk/seasonal-worker-visa", "Seasonal Worker visa: Overview", "You can apply for a Seasonal Worker visa to work in horticulture in the UK for up to 6 months."),
    new_case("objective_073_charity_worker_months", "What is the maximum number of months a Charity Worker visa holder can stay? Reply with one number only.", "work-visas", "number", "12", "https://www.gov.uk/temporary-worker-charity-worker-visa", "Charity Worker visa: Overview", "You can stay for a maximum of 12 months."),
]


def main() -> None:
    retained = []
    for line in V1_PATH.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row["id"] in RETAINED_V1_IDS:
            retained.append(row)

    rows = retained + NEW_CASES
    counts = Counter(row["category"] for row in rows)
    assert len(rows) == 72, len(rows)
    assert set(counts.values()) == {6}, counts
    assert len({row["id"] for row in rows}) == len(rows)
    assert len({row["question"].casefold() for row in rows}) == len(rows)

    V2_PATH.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(rows)} cases to {V2_PATH}")
    print(dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
