"""Generate a human-review workbook for the 150-case objective MC dataset."""

from __future__ import annotations

from collections import Counter
from datetime import date
import json
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation


ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = (
    ROOT
    / "apps"
    / "backend-python"
    / "app"
    / "evaluation"
    / "cases"
    / "govukObjectiveMultipleChoiceSet_v2_150.jsonl"
)
OUTPUT_DIR = ROOT / "outputs" / "objective-mc-150-human-review"
OUTPUT_PATH = OUTPUT_DIR / "O1_MC_150_Human_Review.xlsx"


NAVY = "18324B"
TEAL = "007F7B"
PALE_TEAL = "DDF3F1"
PALE_BLUE = "EAF2F8"
PALE_YELLOW = "FFF4CC"
PALE_GREEN = "E2F0D9"
PALE_RED = "FCE4D6"
PALE_GRAY = "E7E6E6"
WHITE = "FFFFFF"
DARK = "243447"
LIGHT_BORDER = Side(style="thin", color="D9E2E8")


def load_rows() -> list[dict]:
    return [
        json.loads(line)
        for line in DATASET_PATH.read_text(encoding="utf-8-sig").splitlines()
        if line.strip()
    ]


def stem(question: str) -> str:
    return question.split("\n\nChoose one option.", 1)[0].strip()


def add_title(ws, title: str, subtitle: str, end_column: int) -> None:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=end_column)
    ws.cell(1, 1, title)
    ws.cell(1, 1).font = Font(name="Aptos Display", size=18, bold=True, color=WHITE)
    ws.cell(1, 1).fill = PatternFill("solid", fgColor=NAVY)
    ws.cell(1, 1).alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 32

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=end_column)
    ws.cell(2, 1, subtitle)
    ws.cell(2, 1).font = Font(name="Aptos", size=10, color=DARK)
    ws.cell(2, 1).fill = PatternFill("solid", fgColor=PALE_BLUE)
    ws.cell(2, 1).alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[2].height = 32


def build_workbook(rows: list[dict]) -> Workbook:
    wb = Workbook()
    instructions = wb.active
    instructions.title = "Instructions"
    review = wb.create_sheet("Case Review")
    summary = wb.create_sheet("Summary")
    lists = wb.create_sheet("Lists")
    wb.calculation.fullCalcOnLoad = True
    wb.calculation.forceFullCalc = True
    wb.calculation.calcMode = "auto"

    build_instructions(instructions)
    build_review(review, rows)
    build_summary(summary, rows)
    build_lists(lists)
    lists.sheet_state = "hidden"
    wb.active = 0
    return wb


def build_instructions(ws) -> None:
    ws.sheet_view.showGridLines = False
    add_title(
        ws,
        "O1-MC-150 Human Review",
        "Blind-review workbook for the 150-case Agentic RAG / Hybrid RAG objective-accuracy dataset.",
        8,
    )
    rows = [
        ("Purpose", "Confirm that every question has one GOV.UK-supported answer and three clearly incorrect distractors."),
        ("Step 1", "Open Case Review. Read the question, four options and supporting snippet."),
        ("Step 2", "Use the GOV.UK link to confirm the current page, especially for fees, dates, salary thresholds and processing times."),
        ("Step 3", "Choose Reviewer Answer before revealing the hidden Gold Answer and Gold Value columns."),
        ("Step 4", "Complete Source Supports?, Question Clear?, Distractors Valid?, Current GOV.UK? and Review Decision."),
        ("Step 5", "Use Summary to find incomplete, mismatched or revision-required cases."),
        ("Accept", "Use only when the answer, source, wording, distractors and current GOV.UK page all pass."),
        ("Revise Question", "The underlying fact is valid, but the question is ambiguous or misleading."),
        ("Revise Options", "An option is duplicated, implausible, ambiguous or another option could also be correct."),
        ("Update Fact", "The GOV.UK fact has changed since the stored snapshot."),
        ("Replace Source", "The stored snippet or URL does not directly support the intended answer."),
        ("Reject", "The case is unsuitable for deterministic objective scoring."),
        ("Blind-review note", "Columns R and S in Case Review contain the gold label and gold value and are hidden by default."),
        ("Source dataset", str(DATASET_PATH.relative_to(ROOT))),
        ("Workbook generated", date.today().isoformat()),
    ]
    ws.append([])
    ws.cell(4, 1, "Review field")
    ws.cell(4, 2, "Guidance")
    for index, values in enumerate(rows, start=5):
        ws.cell(index, 1, values[0])
        ws.cell(index, 2, values[1])
    ws["A4"].font = ws["B4"].font = Font(bold=True, color=WHITE)
    ws["A4"].fill = ws["B4"].fill = PatternFill("solid", fgColor=TEAL)
    ws.column_dimensions["A"].width = 23
    ws.column_dimensions["B"].width = 105
    for row in ws.iter_rows(min_row=5, max_row=4 + len(rows), min_col=1, max_col=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            cell.border = Border(bottom=LIGHT_BORDER)
    ws.freeze_panes = "A5"


def build_review(ws, rows: list[dict]) -> None:
    ws.sheet_view.showGridLines = False
    add_title(
        ws,
        "Case Review",
        "Yellow columns are reviewer inputs. Gold Answer and Gold Value are hidden in columns R:S for blind review.",
        25,
    )
    headers = [
        "No.", "Case ID", "Category", "Question", "Option A", "Option B", "Option C", "Option D",
        "Reviewer Answer", "Source Supports?", "Question Clear?", "Distractors Valid?", "Current GOV.UK?",
        "Review Decision", "Reviewer", "Review Date", "Comments", "Gold Answer", "Gold Value", "Answer Match?",
        "Source URL", "Supporting Snippet", "Source Accessed At", "Dataset Segment", "Review Result",
    ]
    header_row = 4
    for col, value in enumerate(headers, start=1):
        cell = ws.cell(header_row, col, value)
        cell.font = Font(name="Aptos", size=10, bold=True, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=TEAL)
        cell.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
    ws.row_dimensions[header_row].height = 38

    start_row = 5
    for offset, item in enumerate(rows):
        row_no = start_row + offset
        options = item["options"]
        sources = item.get("gold_sources") or []
        urls = "\n".join(str(source.get("url", "")) for source in sources)
        snippets = "\n\n".join(str(source.get("supporting_snippet", "")) for source in sources)
        gold_label = item["gold_answer"]
        values = [
            offset + 1,
            item["id"],
            item["category"],
            stem(item["question"]),
            options["A"], options["B"], options["C"], options["D"],
            "", "", "", "", "", "", "", "", "",
            gold_label,
            options[gold_label],
            f'=IF(I{row_no}="","",I{row_no}=R{row_no})',
            urls,
            snippets,
            item.get("source_accessed_at", ""),
            "Original 72" if offset < 72 else "New 78",
            (
                f'=IF(N{row_no}="","Not reviewed",'
                f'IF(N{row_no}<>"Accept","Needs revision",'
                f'IF(AND(T{row_no}=TRUE,J{row_no}="Yes",K{row_no}="Yes",'
                f'L{row_no}="Yes",M{row_no}="Yes"),"Pass","Needs adjudication")))'
            ),
        ]
        for col, value in enumerate(values, start=1):
            cell = ws.cell(row_no, col, value)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            cell.border = Border(bottom=LIGHT_BORDER)
        if sources and sources[0].get("url"):
            ws.cell(row_no, 21).hyperlink = sources[0]["url"]
            ws.cell(row_no, 21).style = "Hyperlink"

    end_row = start_row + len(rows) - 1
    widths = {
        "A": 7, "B": 42, "C": 34, "D": 62, "E": 14, "F": 14, "G": 14, "H": 14,
        "I": 17, "J": 18, "K": 17, "L": 19, "M": 18, "N": 22, "O": 17, "P": 14,
        "Q": 42, "R": 14, "S": 16, "T": 15, "U": 48, "V": 72, "W": 18, "X": 16, "Y": 20,
    }
    for column, width in widths.items():
        ws.column_dimensions[column].width = width
    for row_no in range(start_row, end_row + 1):
        ws.row_dimensions[row_no].height = 72

    input_range = ws[f"I{start_row}:Q{end_row}"]
    for row in input_range:
        for cell in row:
            cell.fill = PatternFill("solid", fgColor=PALE_YELLOW)
    for row in ws[f"R{start_row}:T{end_row}"]:
        for cell in row:
            cell.fill = PatternFill("solid", fgColor=PALE_GRAY)

    # Inline lists are intentionally used instead of cross-sheet references so
    # the in-cell dropdown arrows work consistently in both Excel and WPS.
    validations = [
        (f"I{start_row}:I{end_row}", '"A,B,C,D"'),
        (f"J{start_row}:L{end_row}", '"Yes,No,Needs Check"'),
        (f"M{start_row}:M{end_row}", '"Yes,No,Changed,Unavailable"'),
        (
            f"N{start_row}:N{end_row}",
            '"Accept,Revise Question,Revise Options,Update Fact,Replace Source,Reject"',
        ),
    ]
    for target, formula in validations:
        validation = DataValidation(
            type="list",
            formula1=formula,
            allow_blank=True,
            showDropDown=False,
            showInputMessage=True,
            showErrorMessage=True,
        )
        validation.error = "Select a value from the list."
        validation.errorTitle = "Invalid review value"
        validation.prompt = "Choose a review value."
        validation.promptTitle = "Human review"
        ws.add_data_validation(validation)
        validation.add(target)

    ws.conditional_formatting.add(
        f"Y{start_row}:Y{end_row}",
        FormulaRule(formula=[f'$Y{start_row}="Pass"'], fill=PatternFill("solid", fgColor=PALE_GREEN)),
    )
    ws.conditional_formatting.add(
        f"Y{start_row}:Y{end_row}",
        FormulaRule(formula=[f'$Y{start_row}="Needs revision"'], fill=PatternFill("solid", fgColor=PALE_RED)),
    )
    ws.conditional_formatting.add(
        f"Y{start_row}:Y{end_row}",
        FormulaRule(formula=[f'$Y{start_row}="Needs adjudication"'], fill=PatternFill("solid", fgColor=PALE_YELLOW)),
    )
    ws.auto_filter.ref = f"A{header_row}:Y{end_row}"
    ws.freeze_panes = "D5"
    ws.column_dimensions["R"].hidden = True
    ws.column_dimensions["S"].hidden = True


def build_summary(ws, rows: list[dict]) -> None:
    ws.sheet_view.showGridLines = False
    add_title(
        ws,
        "Review Summary",
        "Formula-driven progress and quality checks. Values update when the workbook recalculates in Excel or WPS.",
        11,
    )
    end_row = 4 + len(rows)
    cards = [
        ("Total cases", f'=COUNTA(\'Case Review\'!B5:B{end_row})'),
        ("Reviewed", f'=COUNTIF(\'Case Review\'!N5:N{end_row},"<>")'),
        ("Accepted", f'=COUNTIF(\'Case Review\'!N5:N{end_row},"Accept")'),
        ("Passed", f'=COUNTIF(\'Case Review\'!Y5:Y{end_row},"Pass")'),
        ("Needs revision", f'=COUNTIF(\'Case Review\'!Y5:Y{end_row},"Needs revision")'),
        ("Mismatches", f'=COUNTIF(\'Case Review\'!T5:T{end_row},FALSE)'),
    ]
    for index, (label, formula) in enumerate(cards):
        col = 1 + index * 2
        ws.cell(4, col, label)
        ws.cell(5, col, formula)
        ws.cell(4, col).font = Font(bold=True, color=WHITE)
        ws.cell(4, col).fill = PatternFill("solid", fgColor=TEAL)
        ws.cell(5, col).font = Font(size=16, bold=True, color=NAVY)
        ws.cell(5, col).fill = PatternFill("solid", fgColor=PALE_TEAL)
        ws.cell(4, col).alignment = ws.cell(5, col).alignment = Alignment(horizontal="center")
        ws.merge_cells(start_row=4, start_column=col, end_row=4, end_column=col + 1)
        ws.merge_cells(start_row=5, start_column=col, end_row=5, end_column=col + 1)

    ws["A8"] = "Category"
    ws["B8"] = "Total"
    ws["C8"] = "Reviewed"
    ws["D8"] = "Accepted"
    ws["E8"] = "Pass"
    ws["F8"] = "Needs attention"
    ws["G8"] = "Completion"
    for cell in ws[8][:7]:
        cell.font = Font(bold=True, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=TEAL)
        cell.alignment = Alignment(horizontal="center", wrap_text=True)

    categories = sorted(Counter(row["category"] for row in rows))
    for offset, category in enumerate(categories, start=9):
        ws.cell(offset, 1, category)
        ws.cell(offset, 2, f'=COUNTIF(\'Case Review\'!$C$5:$C${end_row},A{offset})')
        ws.cell(offset, 3, f'=COUNTIFS(\'Case Review\'!$C$5:$C${end_row},A{offset},\'Case Review\'!$N$5:$N${end_row},"<>")')
        ws.cell(offset, 4, f'=COUNTIFS(\'Case Review\'!$C$5:$C${end_row},A{offset},\'Case Review\'!$N$5:$N${end_row},"Accept")')
        ws.cell(offset, 5, f'=COUNTIFS(\'Case Review\'!$C$5:$C${end_row},A{offset},\'Case Review\'!$Y$5:$Y${end_row},"Pass")')
        ws.cell(offset, 6, f'=COUNTIFS(\'Case Review\'!$C$5:$C${end_row},A{offset},\'Case Review\'!$Y$5:$Y${end_row},"Needs revision")+COUNTIFS(\'Case Review\'!$C$5:$C${end_row},A{offset},\'Case Review\'!$Y$5:$Y${end_row},"Needs adjudication")')
        ws.cell(offset, 7, f'=IF(B{offset}=0,0,C{offset}/B{offset})')
        ws.cell(offset, 7).number_format = "0.0%"
        for cell in ws[offset][:7]:
            cell.border = Border(bottom=LIGHT_BORDER)

    ws["I8"] = "Decision"
    ws["J8"] = "Count"
    ws["K8"] = "Rate"
    for cell in ws[8][8:11]:
        cell.font = Font(bold=True, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=TEAL)
        cell.alignment = Alignment(horizontal="center")
    decisions = ["Accept", "Revise Question", "Revise Options", "Update Fact", "Replace Source", "Reject"]
    for offset, decision in enumerate(decisions, start=9):
        ws.cell(offset, 9, decision)
        ws.cell(offset, 10, f'=COUNTIF(\'Case Review\'!$N$5:$N${end_row},I{offset})')
        ws.cell(offset, 11, f'=J{offset}/150')
        ws.cell(offset, 11).number_format = "0.0%"
        for cell in ws[offset][8:11]:
            cell.border = Border(bottom=LIGHT_BORDER)

    widths = {"A": 40, "B": 12, "C": 12, "D": 12, "E": 12, "F": 18, "G": 14, "I": 23, "J": 12, "K": 12}
    for column, width in widths.items():
        ws.column_dimensions[column].width = width
    ws.freeze_panes = "A9"


def build_lists(ws) -> None:
    ws.append(["Answer", "Quality", "Currency", "Decision"])
    rows = [
        ["A", "Yes", "Yes", "Accept"],
        ["B", "No", "No", "Revise Question"],
        ["C", "Needs Check", "Changed", "Revise Options"],
        ["D", None, "Unavailable", "Update Fact"],
        [None, None, None, "Replace Source"],
        [None, None, None, "Reject"],
    ]
    for values in rows:
        ws.append(values)


def verify_workbook(path: Path) -> None:
    wb = load_workbook(path, data_only=False)
    assert wb.sheetnames == ["Instructions", "Case Review", "Summary", "Lists"]
    review = wb["Case Review"]
    assert review.max_row == 154
    assert review["B5"].value
    assert review["B154"].value
    assert review.auto_filter.ref == "A4:Y154"
    assert review.freeze_panes == "D5"
    assert review.column_dimensions["R"].hidden
    assert review.column_dimensions["S"].hidden
    assert review["T5"].value == '=IF(I5="","",I5=R5)'
    assert len(review.data_validations.dataValidation) == 4
    assert wb["Lists"].sheet_state == "hidden"


def main() -> None:
    rows = load_rows()
    if len(rows) != 150:
        raise ValueError(f"Expected 150 dataset rows, got {len(rows)}")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    workbook = build_workbook(rows)
    workbook.save(OUTPUT_PATH)
    verify_workbook(OUTPUT_PATH)
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()
