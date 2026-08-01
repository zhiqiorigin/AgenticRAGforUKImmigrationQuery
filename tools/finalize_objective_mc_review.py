"""Finalize the reviewed 150-case objective multiple-choice dataset and workbook."""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path

from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parents[1]
DATASET = (
    ROOT
    / "apps/backend-python/app/evaluation/cases/govukObjectiveMultipleChoiceSet_v2_150.jsonl"
)
WORKBOOK = (
    ROOT
    / "outputs/objective-mc-150-human-review/O1_MC_150_Human_Review.xlsx"
)
REVIEW_DATE = date(2026, 7, 21)
REVIEW_TAG = "human-reviewed-2026-07-21"


QUESTION_UPDATES = {
    "objective_mc_ext_direct_airside_no_border": (
        "According to GOV.UK, should a traveller changing flights in the UK apply "
        "for a Direct Airside Transit visa when they will not pass through UK "
        "border control?"
    ),
    "objective_mc_ext_asylum_apply_when_unsafe": (
        "Does GOV.UK advise a person to claim asylum on arrival or as soon as they "
        "believe returning would be unsafe?"
    ),
    "objective_mc_ext_bno_adult_high_dependency": (
        "Under the cited BNO rule, can an 'other adult family member' aged 18 or "
        "over apply only if they are highly dependent on the main applicant?"
    ),
    "objective_mc_ext_family_income_benefit_exception": (
        "According to GOV.UK, does the standard minimum income requirement still "
        "apply when the applicant's partner receives one of the listed disability "
        "or carer benefits?"
    ),
    "objective_mc_ext_upper_tribunal_first_tier_decision": (
        "When applying to the Upper Tribunal after a First-tier Tribunal refusal, "
        "must the application include a copy of the First-tier Tribunal decision?"
    ),
    "objective_mc_ext_right_to_rent_england": (
        "According to GOV.UK, must a prospective tenant prove their right to rent "
        "to the landlord before renting in England?"
    ),
}

SOURCE_UPDATES = {
    "objective_mc_004_visitor_uk_company_work": (
        "As a visitor, you cannot work for a UK company or as a self-employed "
        "person unless you’re coming to the UK for a permitted paid engagement."
    ),
    "objective_mc_ext_eta_border_control": (
        "You need an ETA if you’re passing through border control at a UK airport "
        "before continuing your onward journey."
    ),
    "objective_mc_ext_visitor_private_medical": (
        "You can visit the UK for up to 6 months to have private medical treatment "
        "at a hospital or other medical facility."
    ),
    "objective_mc_ext_right_to_work_eligible_documents": (
        "If you’re not a British or Irish citizen, you can prove your right to work "
        "with a share code or your eligible immigration documents."
    ),
}

ANSWER_ADJUDICATIONS = {
    "objective_mc_ext_bno_adult_high_dependency": "B",
    "objective_mc_ext_visitor_business_meetings": "A",
    "objective_mc_ext_visitor_short_study": "B",
    "objective_mc_ext_visitor_private_medical": "D",
    "objective_mc_ext_upe_section_3c_continuation": "D",
}

COMMENTS = {
    "objective_mc_069_eta_guarantee_entry": (
        "Replaced former ETA two-year-validity item because that statement is no "
        "longer present on the current GOV.UK overview."
    ),
    "objective_mc_ext_direct_airside_no_border": "Question clarified after human review.",
    "objective_mc_ext_asylum_apply_when_unsafe": "Question clarified after human review.",
    "objective_mc_ext_bno_adult_high_dependency": (
        "Question clarified; reviewer answer adjudicated to Yes from current GOV.UK."
    ),
    "objective_mc_ext_family_income_benefit_exception": (
        "Question clarified to make the benefit exception explicit."
    ),
    "objective_mc_ext_upper_tribunal_first_tier_decision": (
        "Question clarified to specify the post-refusal Upper Tribunal context."
    ),
    "objective_mc_ext_visitor_business_meetings": (
        "Reviewer answer adjudicated to Yes from current GOV.UK."
    ),
    "objective_mc_ext_visitor_short_study": (
        "Reviewer answer adjudicated to Yes from current GOV.UK."
    ),
    "objective_mc_ext_visitor_private_medical": (
        "Missing answer completed as Yes and supporting snippet expanded."
    ),
    "objective_mc_ext_upe_section_3c_continuation": (
        "Reviewer answer adjudicated to Yes from current GOV.UK."
    ),
    "objective_mc_ext_right_to_rent_england": (
        "Question clarified; the cited source directly supports Yes."
    ),
    "objective_mc_ext_right_to_work_eligible_documents": (
        "Supporting snippet expanded to include the complete rule."
    ),
}


def render_question(question: str, options: dict[str, str]) -> str:
    option_lines = "\n".join(f"{label}. {options[label]}" for label in "ABCD")
    return f"{question}\n\nChoose one option.\n{option_lines}"


def load_rows() -> list[dict]:
    return [
        json.loads(line)
        for line in DATASET.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def update_dataset(rows: list[dict]) -> None:
    by_id = {row["id"]: row for row in rows}

    stale_id = "objective_mc_069_eta_valid_years"
    if stale_id in by_id:
        stale = by_id.pop(stale_id)
    else:
        stale = by_id["objective_mc_069_eta_guarantee_entry"]
    stale.update(
        {
            "id": "objective_mc_069_eta_guarantee_entry",
            "base_case_id": "objective_069_eta_guarantee_entry",
            "question": render_question(
                "Does an ETA guarantee entry to the UK, Jersey, Guernsey or the Isle of Man?",
                {"A": "No", "B": "Yes", "C": "It depends", "D": "Not stated"},
            ),
            "gold_answer": "A",
            "options": {"A": "No", "B": "Yes", "C": "It depends", "D": "Not stated"},
            "gold_sources": [
                {
                    "url": "https://www.gov.uk/eta",
                    "title": "Get an electronic travel authorisation (ETA): Overview",
                    "supporting_snippet": (
                        "An ETA does not guarantee entry to the UK, Jersey, Guernsey "
                        "or the Isle of Man."
                    ),
                }
            ],
            "notes": (
                "O1-MC v2 human-review replacement for a former ETA-validity item "
                "whose supporting statement is no longer present on the current "
                "GOV.UK overview."
            ),
        }
    )
    rows[67] = stale
    by_id[stale["id"]] = stale

    for case_id, question in QUESTION_UPDATES.items():
        row = by_id[case_id]
        row["question"] = render_question(question, row["options"])

    for case_id, snippet in SOURCE_UPDATES.items():
        by_id[case_id]["gold_sources"][0]["supporting_snippet"] = snippet

    for row in rows:
        row["source_accessed_at"] = REVIEW_DATE.isoformat()
        tags = list(row.get("tags") or [])
        if REVIEW_TAG not in tags:
            tags.append(REVIEW_TAG)
        row["tags"] = tags

    DATASET.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )


def update_workbook(rows: list[dict]) -> None:
    workbook = load_workbook(WORKBOOK)
    sheet = workbook["Case Review"]

    for offset, row in enumerate(rows, start=5):
        source = row["gold_sources"][0]
        question = row["question"].split("\n\nChoose one option.", 1)[0]
        values = {
            1: offset - 4,
            2: row["id"],
            3: row["category"],
            4: question,
            5: row["options"]["A"],
            6: row["options"]["B"],
            7: row["options"]["C"],
            8: row["options"]["D"],
            10: "Yes",
            11: "Yes",
            12: "Yes",
            13: "Yes",
            14: "Accept",
            15: "User answers + Codex adjudication",
            16: REVIEW_DATE,
            17: COMMENTS.get(row["id"], ""),
            18: row["gold_answer"],
            19: row["options"][row["gold_answer"]],
            21: source["url"],
            22: source["supporting_snippet"],
            23: row["source_accessed_at"],
        }
        for column, value in values.items():
            sheet.cell(offset, column).value = value

        if row["id"] in ANSWER_ADJUDICATIONS:
            sheet.cell(offset, 9).value = ANSWER_ADJUDICATIONS[row["id"]]

    workbook.calculation.fullCalcOnLoad = True
    workbook.calculation.forceFullCalc = True
    workbook.calculation.calcMode = "auto"
    workbook.save(WORKBOOK)


def validate(rows: list[dict]) -> None:
    if len(rows) != 150:
        raise ValueError(f"Expected 150 rows, found {len(rows)}")
    ids = [row["id"] for row in rows]
    if len(set(ids)) != 150:
        raise ValueError("Duplicate case IDs")
    for row in rows:
        if set(row["options"]) != set("ABCD"):
            raise ValueError(f"Invalid options: {row['id']}")
        if row["gold_answer"] not in row["options"]:
            raise ValueError(f"Invalid gold answer: {row['id']}")
        if REVIEW_TAG not in row["tags"]:
            raise ValueError(f"Missing review tag: {row['id']}")


def main() -> None:
    rows = load_rows()
    update_dataset(rows)
    validate(rows)
    update_workbook(rows)
    print(f"Finalized {len(rows)} cases")
    print(DATASET)
    print(WORKBOOK)


if __name__ == "__main__":
    main()
