"""Excel export for generated test suites, with a built-in review column and summary.

The "Review" column has a dropdown (Useful / Needs edit / Wrong or duplicate).
The "Summary" sheet counts the choices with formulas, so a manual quality
review produces honest numbers automatically.
"""
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

HEADER_FILL = PatternFill("solid", start_color="1F3A5F")
HEADER_FONT = Font(bold=True, color="FFFFFF")
PRIORITY_FILL = {
    "High": PatternFill("solid", start_color="F8D7DA"),
    "Medium": PatternFill("solid", start_color="FFF3CD"),
    "Low": PatternFill("solid", start_color="D4EDDA"),
}
REVIEW_CHOICES = ["Useful", "Needs edit", "Wrong or duplicate"]


def _style_header(ws, widths):
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
        cell = ws.cell(row=1, column=i)
        cell.fill, cell.font = HEADER_FILL, HEADER_FONT
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    ws.freeze_panes = "A2"


def test_suite_to_xlsx(result: dict) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Test cases"
    ws.append(["ID", "Requirement", "Title", "Type", "Priority", "Preconditions",
               "Steps", "Expected result", "Review", "Reviewer notes"])
    for tc in result["test_cases"]:
        steps = tc.get("steps", [])
        if isinstance(steps, list):
            steps = "\n".join(f"{i}. {s}" for i, s in enumerate(steps, start=1))
        ws.append([tc.get("id", ""), tc.get("requirement", ""), tc.get("title", ""),
                   tc.get("type", ""), tc.get("priority", ""), tc.get("preconditions", ""),
                   steps, tc.get("expected", ""), None, None])
    _style_header(ws, [9, 34, 40, 11, 10, 30, 52, 44, 20, 36])
    n = len(result["test_cases"])
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(vertical="top", wrap_text=True)
        fill = PRIORITY_FILL.get(str(row[4].value))
        if fill:
            row[4].fill = fill
    last = max(n + 1, 2)
    dv = DataValidation(type="list", formula1='"' + ",".join(REVIEW_CHOICES) + '"', allow_blank=True)
    dv.error, dv.errorTitle = "Pick one of the listed choices.", "Invalid review"
    ws.add_data_validation(dv)
    dv.add(f"I2:I{last}")
    ws.auto_filter.ref = f"A1:J{last}"

    amb = wb.create_sheet("Questions for client")
    amb.append(["Requirement", "Issue", "Question to ask"])
    for a in result.get("ambiguities", []):
        amb.append([a.get("requirement", ""), a.get("issue", ""), a.get("question", "")])
    _style_header(amb, [40, 45, 55])
    for row in amb.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(vertical="top", wrap_text=True)

    rng = f"'Test cases'!$I$2:$I${last}"
    summ = wb.create_sheet("Summary")
    summ.append(["Metric", "Value"])
    summ.append(["Total test cases", f"=COUNTA('Test cases'!$A$2:$A${last})"])
    summ.append(["Useful", f'=COUNTIF({rng},"Useful")'])
    summ.append(["Needs edit", f'=COUNTIF({rng},"Needs edit")'])
    summ.append(["Wrong or duplicate", f'=COUNTIF({rng},"Wrong or duplicate")'])
    summ.append(["Reviewed so far", "=B3+B4+B5"])
    summ.append(["Not yet reviewed", "=B2-B6"])
    summ.append(["% useful (of reviewed)", '=IF(B6=0,"",B3/B6)'])
    summ.append(["% useful or fixable (of reviewed)", '=IF(B6=0,"",(B3+B4)/B6)'])
    summ["B8"].number_format = "0%"
    summ["B9"].number_format = "0%"
    summ.append([])
    summ.append(["How to use", "Pick a value in the Review column of the 'Test cases' sheet for each case. These numbers update automatically."])
    _style_header(summ, [36, 60])
    summ["B11"].alignment = Alignment(wrap_text=True, vertical="top")

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
