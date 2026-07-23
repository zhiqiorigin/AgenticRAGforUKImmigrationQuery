"""Build the 150-case O1-MC v2 development-visible objective dataset.

The first 72 records are preserved byte-for-byte at the data-model level from
O1-MC v1.  The additional 78 records are curated single-fact projections of
GOV.UK evidence snippets already reviewed for Evidence Test Set 250 v3.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal
import hashlib
import json
from pathlib import Path

from app.evaluation.cases.build_objective_multiple_choice_v1 import (
    BOOLEAN_DISTRACTORS,
    LABELS,
    load_jsonl,
)


HERE = Path(__file__).resolve().parent
BASE_MC_PATH = HERE / "govukObjectiveMultipleChoiceSet_v1.jsonl"
EVIDENCE_PATH = HERE / "govukEvidenceTestSet250_v3.jsonl"
FEE_EVIDENCE_PATH = HERE / "govukFeeAccuracyTestSet_v3.jsonl"
OUTPUT_PATH = HERE / "govukObjectiveMultipleChoiceSet_v2_150.jsonl"


@dataclass(frozen=True)
class FactSpec:
    slug: str
    category: str
    source_prefix: str
    source_index: int
    question: str
    answer_type: str
    gold_value: str


def fact(
    slug: str,
    category: str,
    source_prefix: str,
    source_index: int,
    question: str,
    answer_type: str,
    gold_value: str,
) -> FactSpec:
    return FactSpec(slug, category, source_prefix, source_index, question, answer_type, gold_value)


ADDITIONAL_FACTS = (
    # arriving-in-the-uk: 7 additions, 13 total with O1-MC v1.
    fact("eta_border_control", "arriving-in-the-uk", "govuk_ev_007_", 0, "Is an ETA required when a transit passenger passes through UK border control?", "boolean", "yes"),
    fact("direct_airside_no_border", "arriving-in-the-uk", "govuk_ev_008_", 1, "Is the Direct Airside Transit visa the relevant transit visa when the traveller will not pass through UK border control?", "boolean", "yes"),
    fact("ukvi_name_waiting", "arriving-in-the-uk", "govuk_ev_119_", 0, "Can a person change their name in their UKVI account while waiting for a visa decision?", "boolean", "no"),
    fact("ukvi_passport_waiting", "arriving-in-the-uk", "govuk_ev_119_", 0, "Can a person change their passport or travel document in their UKVI account while waiting for a visa decision?", "boolean", "no"),
    fact("ukvi_add_nationality", "arriving-in-the-uk", "govuk_ev_119_", 1, "Can a person add or change a nationality in their UKVI account?", "boolean", "yes"),
    fact("ukvi_add_passport", "arriving-in-the-uk", "govuk_ev_119_", 2, "Can a person add another passport or travel document to their UKVI account?", "boolean", "yes"),
    fact("eta_apply_for_others", "arriving-in-the-uk", "govuk_ev_006_", 1, "Can someone submit an ETA application for another person?", "boolean", "yes"),

    # asylum: 7 additions, 13 total.
    fact("asylum_apply_when_unsafe", "asylum", "govuk_ev_055_", 2, "Should a person claim asylum on arrival or as soon as they believe returning would be unsafe?", "boolean", "yes"),
    fact("asylum_dependants_under_18", "asylum", "govuk_ev_057_", 0, "Must children included as dependants on an asylum claim be under 18 and with the applicant in the UK?", "boolean", "yes"),
    fact("asylum_dependants_refugee_status", "asylum", "govuk_ev_057_", 2, "Do asylum dependants automatically receive refugee status without making their own asylum claim?", "boolean", "no"),
    fact("asylum_post_2026_permission_months", "asylum", "govuk_ev_139_", 0, "What minimum number of months of permission is stated for refugee status or humanitarian protection on claims made on or after 2 March 2026?", "number", "30"),
    fact("asylum_renewal_window_days", "asylum", "govuk_ev_139_", 1, "Within how many days of current permission expiring must protection permission be renewed under the cited guidance?", "number", "28"),
    fact("asylum_refugee_integration_loan", "asylum", "govuk_ev_139_", 2, "Can a person granted refugee status or humanitarian protection apply for a refugee integration loan?", "boolean", "yes"),
    fact("asylum_identity_originals", "asylum", "govuk_ev_v3_multi_046_", 2, "Does the asylum-interview guidance require original identity documents rather than copies?", "boolean", "yes"),

    # commonwealth-british-nationals-overseas: 7 additions, 13 total.
    fact("bno_child_birth_year", "commonwealth-british-nationals-overseas", "govuk_ev_041_", 1, "In what year does the cited BNO child eligibility date begin?", "number", "1979"),
    fact("bno_most_benefits", "commonwealth-british-nationals-overseas", "govuk_ev_043_", 2, "Can a BNO visa holder usually claim most UK benefits?", "boolean", "no"),
    fact("bno_child_dependant_age", "commonwealth-british-nationals-overseas", "govuk_ev_044_", 1, "Under what age is a child or grandchild listed as a BNO dependant?", "number", "18"),
    fact("bno_adult_high_dependency", "commonwealth-british-nationals-overseas", "govuk_ev_044_", 2, "Must an adult BNO family member be highly dependent on the main applicant to apply under the cited rule?", "boolean", "yes"),
    fact("bno_settlement_early_days", "commonwealth-british-nationals-overseas", "govuk_ev_045_", 1, "How many days before completing five years may a BNO settlement application be submitted?", "number", "28"),
    fact("bno_absence_days", "commonwealth-british-nationals-overseas", "govuk_ev_045_", 2, "What is the stated maximum number of days outside the UK in any 12-month period for the cited BNO settlement rule?", "number", "180"),
    fact("bno_financial_evidence_months", "commonwealth-british-nationals-overseas", "govuk_ev_111_", 0, "For how many months must a BNO applicant usually show funds to support the family in the UK?", "number", "6"),

    # eu-eea-swiss: 7 additions, 13 total.
    fact("euss_family_permit_free", "eu-eea-swiss", "govuk_ev_047_", 0, "Is it free to apply for an EU Settlement Scheme family permit?", "boolean", "yes"),
    fact("euss_settled_status_years", "eu-eea-swiss", "govuk_ev_048_", 1, "After how many consecutive years in the UK is a person usually eligible for EUSS settled status?", "number", "5"),
    fact("euss_application_free", "eu-eea-swiss", "govuk_ev_048_", 2, "Is it free to apply to the EU Settlement Scheme?", "boolean", "yes"),
    fact("euss_late_application", "eu-eea-swiss", "govuk_ev_049_", 0, "Can an eligible person still make a late EU Settlement Scheme application in the circumstances described by GOV.UK?", "boolean", "yes"),
    fact("euss_relationship_start_year", "eu-eea-swiss", "govuk_ev_117_", 0, "By the end of what year must the cited EUSS partner relationship normally have started?", "number", "2020"),
    fact("euss_descendant_under_age", "eu-eea-swiss", "govuk_ev_117_", 1, "Under what age is a child, grandchild or great-grandchild listed in the cited EUSS family relationship rule?", "number", "21"),
    fact("euss_link_child_application", "eu-eea-swiss", "govuk_ev_141_", 0, "Can a child's EUSS application be linked to the parent's application?", "boolean", "yes"),

    # family-visas: 7 additions, 13 total.
    fact("family_income_benefit_exception", "family-visas", "govuk_ev_036_", 0, "Must the standard minimum income requirement be met when the partner receives one of the listed disability or carer benefits?", "boolean", "no"),
    fact("family_parent_care_child", "family-visas", "govuk_ev_037_", 0, "Can a parent apply for a family visa to live in the UK to care for their child?", "boolean", "yes"),
    fact("family_parent_child_in_uk", "family-visas", "govuk_ev_037_", 1, "Must the child be living in the UK for the cited parent family-visa route?", "boolean", "yes"),
    fact("family_parent_child_british_irish", "family-visas", "govuk_ev_037_", 2, "Can having a British or Irish child satisfy the cited child-status condition for the parent route?", "boolean", "yes"),
    fact("family_uk_born_same_permission", "family-visas", "govuk_ev_038_", 0, "Does a UK-born child receive the same permission to stay as their parent under the cited family guidance?", "boolean", "yes"),
    fact("family_current_passport", "family-visas", "govuk_ev_039_", 0, "Is a current passport or other valid travel ID listed for a family visa application?", "boolean", "yes"),
    fact("family_approved_evisa", "family-visas", "govuk_ev_134_", 0, "Will an approved family visa applicant receive an eVisa under the cited guidance?", "boolean", "yes"),

    # immigration-appeals: 7 additions, 13 total.
    fact("upper_tribunal_first_tier_decision", "immigration-appeals", "govuk_ev_121_", 0, "Must an Upper Tribunal immigration appeal include the First-tier Tribunal decision?", "boolean", "yes"),
    fact("upper_tribunal_refusal_notice", "immigration-appeals", "govuk_ev_121_", 1, "Must the relevant First-tier Tribunal refusal notice be included with the cited Upper Tribunal appeal?", "boolean", "yes"),
    fact("upper_tribunal_reasons_statement", "immigration-appeals", "govuk_ev_121_", 2, "Must the appellant provide a statement explaining the alleged First-tier Tribunal mistake?", "boolean", "yes"),
    fact("upper_tribunal_after_refusal", "immigration-appeals", "govuk_ev_169_", 0, "Can a person apply directly to the Upper Tribunal for permission after the First-tier Tribunal refuses permission?", "boolean", "yes"),
    fact("upper_tribunal_permission_form", "immigration-appeals", "govuk_ev_169_", 1, "Must the Upper Tribunal permission request form be completed and sent with the appropriate documents?", "boolean", "yes"),
    fact("upper_tribunal_hearing_choice", "immigration-appeals", "govuk_ev_169_", 2, "Must an Upper Tribunal permission request state whether a hearing is wanted?", "boolean", "yes"),
    fact("iaa_registration_required", "immigration-appeals", "govuk_ev_146_", 0, "Must a person apply for IAA registration to provide immigration advice or services under the cited guidance?", "boolean", "yes"),

    # settle-in-the-uk: 6 additions, 12 total.
    fact("ilr_family_earliest_days", "settle-in-the-uk", "govuk_ev_059_", 1, "How many days before meeting the requirements is the earliest cited family ILR application date?", "number", "28"),
    fact("ilr_family_wait_expiry", "settle-in-the-uk", "govuk_ev_059_", 2, "Should a family ILR applicant wait until their current visa expires before applying?", "boolean", "no"),
    fact("domestic_abuse_temporary_permission", "settle-in-the-uk", "govuk_ev_089_", 0, "Can a domestic-abuse settlement applicant obtain permission to stay while awaiting the settlement decision?", "boolean", "yes"),
    fact("domestic_abuse_benefits", "settle-in-the-uk", "govuk_ev_089_", 1, "Can an eligible domestic-abuse settlement applicant apply for benefits while waiting?", "boolean", "yes"),
    fact("ancestry_adult_child_age", "settle-in-the-uk", "govuk_ev_107_", 1, "At what age is a previously dependent UK Ancestry child treated as an adult in the cited settlement guidance?", "number", "18"),
    fact("super_priority_weekday_days", "settle-in-the-uk", "govuk_ev_147_", 0, "By the end of how many working days is the cited faster decision usually provided after weekday document upload?", "number", "1"),

    # student-visas: 6 additions, 12 total.
    fact("graduate_after_2027_months", "student-visas", "govuk_ev_028_", 0, "How many months does a non-doctoral Graduate visa last for an application made on or after 1 January 2027?", "number", "18"),
    fact("graduate_apply_outside_uk", "student-visas", "govuk_ev_027_", 0, "Can a Graduate visa application be made from outside the UK?", "boolean", "no"),
    fact("graduate_complete_course", "student-visas", "govuk_ev_029_", 0, "Must the relevant course have been successfully completed for a Graduate visa?", "boolean", "yes"),
    fact("graduate_dependant_separate_application", "student-visas", "govuk_ev_088_", 0, "Must each Graduate visa family member complete a separate application?", "boolean", "yes"),
    fact("student_government_course_months", "student-visas", "govuk_ev_025_", 1, "A government-sponsored Student course must last longer than how many months for the cited dependant condition?", "number", "6"),
    fact("child_student_vacation_full_time", "student-visas", "govuk_ev_031_", 1, "Can an eligible Child Student work full-time during vacations?", "boolean", "yes"),

    # tourist-short-stay-visas: 6 additions, 12 total.
    fact("visitor_business_meetings", "tourist-short-stay-visas", "govuk_ev_003_", 1, "Can a Standard Visitor attend interviews, meetings, conferences and seminars?", "boolean", "yes"),
    fact("visitor_short_study", "tourist-short-stay-visas", "govuk_ev_004_", 1, "Can a Standard Visitor study, do a placement or take an exam where the visitor rules allow it?", "boolean", "yes"),
    fact("visitor_private_medical", "tourist-short-stay-visas", "govuk_ev_005_", 0, "Can the Standard Visitor route cover a visit for permitted private medical treatment?", "boolean", "yes"),
    fact("marriage_visitor_apply_before_arrival", "tourist-short-stay-visas", "govuk_ev_112_", 0, "Must a required Marriage Visitor visa be obtained before travelling to the UK?", "boolean", "yes"),
    fact("dual_expired_passport_year", "tourist-short-stay-visas", "govuk_ev_113_", 0, "From what issue year can the cited expired UK passport rule apply to a dual citizen?", "number", "1989"),
    fact("visitor_decision_weeks", "tourist-short-stay-visas", "govuk_ev_162_", 0, "How many weeks does a Standard Visitor visa decision usually take after the online application, identity proof and documents are completed?", "number", "3"),

    # ukrainian-nationals: 6 additions, 12 total.
    fact("homes_ukraine_accommodation_months", "ukrainian-nationals", "govuk_ev_110_", 1, "For how many months must a Homes for Ukraine sponsor be able to provide accommodation?", "number", "6"),
    fact("upe_section_3c_continuation", "ukrainian-nationals", "govuk_ev_130_", 0, "Does current permission continue under section 3C when an in-time UPE application is awaiting a decision?", "boolean", "yes"),
    fact("upe_expired_brp_identity", "ukrainian-nationals", "govuk_ev_142_", 0, "Can an expired BRP be used for UPE identity proof when a valid passport was previously provided to the Home Office?", "boolean", "yes"),
    fact("upe_reuse_biometrics", "ukrainian-nationals", "govuk_ev_087_", 0, "May a UPE applicant be able to reuse previously submitted biometrics?", "boolean", "yes"),
    fact("homes_ukraine_wait_before_travel", "ukrainian-nationals", "govuk_ev_090_", 1, "Must a Homes for Ukraine applicant wait for a visa decision before travelling to the UK?", "boolean", "yes"),
    fact("homes_ukraine_evisa_only", "ukrainian-nationals", "govuk_ev_090_", 2, "Does a successful cited Homes for Ukraine application result in an eVisa only?", "boolean", "yes"),

    # what-you-need-to-do: 6 additions, 12 total.
    fact("right_to_rent_england", "what-you-need-to-do", "govuk_ev_053_", 0, "Is proof of right to rent required before renting in England?", "boolean", "yes"),
    fact("right_to_rent_outside_england", "what-you-need-to-do", "govuk_ev_053_", 2, "Is proof of right to rent required in Wales, Scotland or Northern Ireland under the cited service?", "boolean", "no"),
    fact("brps_replaced_by_evisas", "what-you-need-to-do", "govuk_ev_054_", 0, "Does the cited GOV.UK guidance state that all BRPs have expired and been replaced by eVisas?", "boolean", "yes"),
    fact("employer_reject_eligible_document", "what-you-need-to-do", "govuk_ev_051_", 2, "Can an employer reject an application because the applicant used an eligible immigration document to prove right to work?", "boolean", "no"),
    fact("right_to_work_eligible_documents", "what-you-need-to-do", "govuk_ev_051_", 1, "Can a non-British or non-Irish citizen use eligible immigration documents to prove right to work?", "boolean", "yes"),
    fact("evisa_digital_record", "what-you-need-to-do", "govuk_ev_054_", 1, "Is an eVisa a digital record of identity and immigration status?", "boolean", "yes"),

    # work-visas: 6 additions, 12 total.
    fact("skilled_worker_confirmed_offer", "work-visas", "govuk_ev_011_", 0, "Can a Skilled Worker visa be applied for before the applicant has a confirmed job offer?", "boolean", "no"),
    fact("skilled_worker_salary_threshold", "work-visas", "govuk_ev_012_", 0, "What annual salary in pounds is stated as the cited Skilled Worker general threshold?", "number", "41700"),
    fact("senior_specialist_cos_months", "work-visas", "govuk_ev_106_", 1, "Within how many months of receiving the certificate of sponsorship must a Senior or Specialist Worker visa application be made?", "number", "3"),
    fact("hpi_qualification_years", "work-visas", "govuk_ev_138_", 0, "Within how many years must an HPI qualification have been awarded?", "number", "5"),
    fact("turkish_worker_decision_months", "work-visas", "govuk_ev_160_", 0, "How many months does the cited Turkish Worker extension decision usually take?", "number", "6"),
    fact("health_care_lower_salary", "work-visas", "govuk_ev_135_", 0, "What salary in pounds is cited when describing possible lower-salary Health and Care Worker eligibility?", "number", "31300"),
)


NEW_NUMERIC_DISTRACTORS = {
    "1": ("2", "5", "10"),
    "3": ("1", "6", "12"),
    "5": ("2", "3", "10"),
    "6": ("3", "12", "18"),
    "18": ("12", "21", "24"),
    "21": ("18", "25", "30"),
    "28": ("14", "21", "30"),
    "30": ("12", "24", "36"),
    "180": ("90", "120", "270"),
    "1979": ("1971", "1983", "1997"),
    "1989": ("1973", "2000", "2010"),
    "2020": ("2016", "2021", "2024"),
    "31300": ("26000", "29000", "41700"),
    "41700": ("31300", "38700", "50000"),
}


# Six 13-case categories contribute two extra A labels, two B labels, one C,
# and one D.  Together with the 12-case categories this gives 38/38/37/37.
CATEGORY_EXTRA_LABEL = {
    "arriving-in-the-uk": "A",
    "asylum": "A",
    "commonwealth-british-nationals-overseas": "B",
    "eu-eea-swiss": "B",
    "family-visas": "C",
    "immigration-appeals": "D",
}


# These within-category label swaps remove answer-type/label correlation while
# leaving every category target and every fact unchanged.
TYPE_BALANCE_SWAPS = (
    ("bno_child_birth_year", "bno_adult_high_dependency"),
    ("euss_descendant_under_age", "euss_family_permit_free"),
    ("ancestry_adult_child_age", "domestic_abuse_temporary_permission"),
    ("student_government_course_months", "graduate_apply_outside_uk"),
)


def resolve_source(rows: list[dict], prefix: str) -> dict:
    matches = [row for row in rows if str(row["id"]).startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"Expected one evidence source for {prefix!r}, got {len(matches)}")
    return matches[0]


def load_evidence_rows() -> list[dict]:
    """Merge reviewed evidence sources while preserving one row per case ID."""
    merged: dict[str, dict] = {}
    for path in (EVIDENCE_PATH, FEE_EVIDENCE_PATH):
        for row in load_jsonl(path):
            merged.setdefault(str(row["id"]), row)
    return list(merged.values())


def assign_additional_labels(base_rows: list[dict]) -> dict[str, str]:
    base_counts: dict[str, Counter] = defaultdict(Counter)
    for row in base_rows:
        base_counts[str(row["category"])][str(row["gold_answer"])] += 1

    specs_by_category: dict[str, list[FactSpec]] = defaultdict(list)
    for spec in ADDITIONAL_FACTS:
        specs_by_category[spec.category].append(spec)

    assignments: dict[str, str] = {}
    for category, specs in sorted(specs_by_category.items()):
        target = Counter({label: 3 for label in LABELS})
        if category in CATEGORY_EXTRA_LABEL:
            target[CATEGORY_EXTRA_LABEL[category]] += 1
        needed = target - base_counts[category]
        labels = [label for label in LABELS for _ in range(needed[label])]
        if len(labels) != len(specs):
            raise ValueError(f"Label target mismatch for {category}: {needed}")
        ranked = sorted(
            specs,
            key=lambda spec: hashlib.sha256(f"o1-mc-v2-150:{spec.slug}".encode()).hexdigest(),
        )
        for spec, label in zip(ranked, labels):
            assignments[spec.slug] = label
    for numeric_slug, boolean_slug in TYPE_BALANCE_SWAPS:
        assignments[numeric_slug], assignments[boolean_slug] = (
            assignments[boolean_slug],
            assignments[numeric_slug],
        )
    return assignments


def option_values(spec: FactSpec) -> list[str]:
    if spec.answer_type == "boolean":
        gold = "Yes" if spec.gold_value.casefold() == "yes" else "No"
        opposite = "No" if gold == "Yes" else "Yes"
        return [gold, opposite, *BOOLEAN_DISTRACTORS]
    if spec.answer_type == "number":
        distractors = NEW_NUMERIC_DISTRACTORS.get(spec.gold_value)
        if distractors is None:
            raise ValueError(f"No reviewed distractors for {spec.slug}: {spec.gold_value}")
        values = [spec.gold_value, *distractors]
        if len({Decimal(value) for value in values}) != 4:
            raise ValueError(f"Duplicate numeric options for {spec.slug}")
        return values
    raise ValueError(f"Unsupported answer type for {spec.slug}: {spec.answer_type}")


def build_options(values: list[str], gold_label: str) -> dict[str, str]:
    gold, *distractors = values
    result: dict[str, str] = {}
    distractor_index = 0
    for label in LABELS:
        if label == gold_label:
            result[label] = gold
        else:
            result[label] = distractors[distractor_index]
            distractor_index += 1
    return result


def build_additional_case(
    spec: FactSpec,
    *,
    gold_label: str,
    evidence_rows: list[dict],
) -> dict:
    source_case = resolve_source(evidence_rows, spec.source_prefix)
    sources = list(source_case.get("gold_sources") or [])
    if not 0 <= spec.source_index < len(sources):
        raise ValueError(f"Invalid source index for {spec.slug}")
    source = sources[spec.source_index]
    options = build_options(option_values(spec), gold_label)
    option_block = "\n".join(f"{label}. {options[label]}" for label in LABELS)
    return {
        "id": f"objective_mc_ext_{spec.slug}",
        "base_case_id": f"{source_case['id']}#source-{spec.source_index}",
        "question": f"{spec.question.rstrip()}\n\nChoose one option.\n{option_block}",
        "category": spec.category,
        "intent": "objective_multiple_choice",
        "acceptable_answer_type": "direct_answer",
        "objective_answer_type": "choice",
        "gold_answer": gold_label,
        "acceptable_answers": [],
        "options": options,
        "gold_sources": [source],
        "source_accessed_at": source_case.get("source_accessed_at"),
        "tags": ["multiple-choice", "derived-from-evidence-v3", "development-visible"],
        "notes": (
            "O1-MC v2 150-case extension. The single objective fact is projected from a "
            "reviewed GOV.UK evidence snippet in Evidence Test Set 250 v3; human review is "
            "still required before a formal dissertation freeze."
        ),
    }


def build_rows(base_rows: list[dict], evidence_rows: list[dict]) -> list[dict]:
    assignments = assign_additional_labels(base_rows)
    additions = [
        build_additional_case(
            spec,
            gold_label=assignments[spec.slug],
            evidence_rows=evidence_rows,
        )
        for spec in ADDITIONAL_FACTS
    ]
    rows = [*base_rows, *additions]
    validate_rows(rows, base_rows=base_rows)
    return rows


def validate_rows(rows: list[dict], *, base_rows: list[dict]) -> None:
    if len(ADDITIONAL_FACTS) != 78:
        raise ValueError(f"Expected 78 additional facts, got {len(ADDITIONAL_FACTS)}")
    if len(rows) != 150:
        raise ValueError(f"Expected 150 rows, got {len(rows)}")
    if rows[: len(base_rows)] != base_rows:
        raise ValueError("The original 72 O1-MC v1 rows changed")
    ids = [str(row["id"]) for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate case IDs")

    category_counts = Counter(str(row["category"]) for row in rows)
    if sorted(category_counts.values()) != [12] * 6 + [13] * 6:
        raise ValueError(f"Categories are not near-balanced: {category_counts}")
    label_counts = Counter(str(row["gold_answer"]) for row in rows)
    if label_counts != Counter({"A": 38, "B": 38, "C": 37, "D": 37}):
        raise ValueError(f"Gold labels are not near-balanced: {label_counts}")

    type_label_counts: dict[str, Counter] = defaultdict(Counter)
    for row in rows:
        gold_value = str(row["options"][row["gold_answer"]])
        value_type = "boolean" if gold_value in {"Yes", "No"} else "number"
        type_label_counts[value_type][row["gold_answer"]] += 1
    if type_label_counts["boolean"] != Counter({label: 18 for label in LABELS}):
        raise ValueError(f"Boolean labels are not balanced: {type_label_counts['boolean']}")
    if type_label_counts["number"] != Counter({"A": 20, "B": 20, "C": 19, "D": 19}):
        raise ValueError(f"Numeric labels are not near-balanced: {type_label_counts['number']}")

    for row in rows:
        if set(row["options"]) != set(LABELS):
            raise ValueError(f"Invalid option labels: {row['id']}")
        if row["gold_answer"] not in row["options"]:
            raise ValueError(f"Missing gold option: {row['id']}")
        if len({str(value).casefold() for value in row["options"].values()}) != 4:
            raise ValueError(f"Duplicate option values: {row['id']}")
        sources = list(row.get("gold_sources") or [])
        if not sources or not all(source.get("url") and source.get("supporting_snippet") for source in sources):
            raise ValueError(f"Incomplete GOV.UK source: {row['id']}")


def main() -> None:
    rows = build_rows(load_jsonl(BASE_MC_PATH), load_evidence_rows())
    OUTPUT_PATH.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(rows)} cases to {OUTPUT_PATH}")
    print("categories", dict(sorted(Counter(row["category"] for row in rows).items())))
    print("labels", dict(sorted(Counter(row["gold_answer"] for row in rows).items())))


if __name__ == "__main__":
    main()
