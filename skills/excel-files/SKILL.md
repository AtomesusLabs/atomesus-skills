---
name: excel-files
description: Creates, edits and analyses spreadsheets (.xlsx, .xlsm, .csv, .tsv) with openpyxl and pandas. Use when the user asks to build an Excel workbook or financial model, add formulas, format cells, add charts or conditional formatting, clean or convert CSV data, read values from a spreadsheet, or fix formula errors like #REF! or #DIV/0!.
license: Apache-2.0
metadata:
  author: Atomesus Research Labs
  version: "1.0.0"
---

# Excel files

Build workbooks that stay live (formulas, not pasted numbers), look deliberate, and contain zero formula errors when opened.

## Workflow

1. Read `.atomesusrules` or `AGENTS.md` first; follow project rules on templates, number formats, colours and output folders.
2. Pick the tool:

   | Need | Tool |
   |---|---|
   | Formulas, formatting, charts, editing an existing workbook | `openpyxl` |
   | Bulk analysis, cleaning, joins, pivots, CSV/TSV | `pandas` |
   | Dump a DataFrame, then style it | `pandas.to_excel` followed by `openpyxl` |
   | Compute formula results and check errors | `scripts/recalc.py` |

3. Check libraries; if missing ask to run `pip install openpyxl pandas`.
4. For an existing file, inspect first: sheet names, `ws.dimensions`, header row, where formulas are, merged cells, existing number formats. Match the existing conventions rather than imposing new ones.
5. Lay out the sheet: inputs and assumptions in their own labelled cells, calculations referencing them, outputs clearly separated. One header row, no blank rows inside a data block.
6. Write values and **formulas**, then formatting, then charts.
7. Save, then run `python scripts/recalc.py book.xlsx` and fix every reported error. Repeat until `status` is `ok`.
8. Finish "Verify before delivering" and report using the output format below.

## Writing with openpyxl

```python
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

wb = Workbook()
ws = wb.active
ws.title = "Sales"

ws.append(["Region", "Units", "Unit price", "Revenue", "Share"])
data = [("North", 120, 40.0), ("South", 95, 38.0), ("East", 143, 41.5)]
for region, units, price in data:
    ws.append([region, units, price])

first, last = 2, 1 + len(data)
total = last + 1
for r in range(first, last + 1):
    ws[f"D{r}"] = f"=B{r}*C{r}"
    ws[f"E{r}"] = f"=IF($D${total}=0,0,D{r}/$D${total})"
ws[f"A{total}"] = "Total"
ws[f"B{total}"] = f"=SUM(B{first}:B{last})"
ws[f"D{total}"] = f"=SUM(D{first}:D{last})"

header_fill = PatternFill("solid", start_color="1F3A5F")
for cell in ws[1]:
    cell.font = Font(bold=True, color="FFFFFF")
    cell.fill = header_fill
    cell.alignment = Alignment(horizontal="center")
for cell in ws[total]:
    cell.font = Font(bold=True)

for r in range(first, total + 1):
    ws[f"B{r}"].number_format = "#,##0"
    ws[f"C{r}"].number_format = "#,##0.00"
    ws[f"D{r}"].number_format = "#,##0.00"
    ws[f"E{r}"].number_format = "0.0%"

for idx, width in enumerate((14, 10, 12, 14, 10), start=1):
    ws.column_dimensions[get_column_letter(idx)].width = width
ws.freeze_panes = "A2"                  # rows above and columns left of this cell stay fixed
ws.auto_filter.ref = f"A1:E{last}"

ws.conditional_formatting.add(f"D{first}:D{last}", ColorScaleRule(
    start_type="min", start_color="FFFFFF", end_type="max", end_color="63BE7B"))
ws.conditional_formatting.add(f"B{first}:B{last}", CellIsRule(
    operator="lessThan", formula=["100"], font=Font(color="9C0006"),
    fill=PatternFill("solid", start_color="FFC7CE", end_color="FFC7CE")))

chart = BarChart()
chart.title = "Revenue by region"
chart.y_axis.title = "Revenue"
chart.add_data(Reference(ws, min_col=4, min_row=1, max_row=last), titles_from_data=True)
chart.set_categories(Reference(ws, min_col=1, min_row=first, max_row=last))
chart.width, chart.height = 16, 8       # centimetres
ws.add_chart(chart, "G2")

wb.save("sales.xlsx")
```

### Formulas, not results

- Anything derived from other cells is a formula string starting with `=`. Do not compute in Python and paste the number: the sheet must update when the user changes an input.
- Put constants (tax rate, growth, FX) in labelled input cells and reference them with absolute addresses (`$B$2`). No magic numbers inside formulas.
- Use English function names and comma separators regardless of the user's locale; the file format stores them that way.
- Cross-sheet references: `='Q1 Data'!B2` (quote names that contain spaces).
- Guard divisions and lookups: `=IF(B2=0,0,A2/B2)`, `=IFERROR(VLOOKUP(...),"")`. Use `IFERROR` only where an error is an expected, harmless case; do not blanket-hide real mistakes.
- Functions newer than Excel 2010 (`XLOOKUP`, `FILTER`, `LET`, `TEXTJOIN`) need the `_xlfn.` prefix when written by openpyxl and may not compute in LibreOffice. Prefer `INDEX`/`MATCH` and `SUMIFS` for portability.
- Dates: write `datetime.date` objects and set `number_format = "yyyy-mm-dd"`. Never write dates as strings.

### Formatting reference

- Number formats: `"#,##0"`, `"#,##0.00"`, `"0.0%"`, `"yyyy-mm-dd"`, negatives in parentheses `"#,##0;(#,##0)"`, thousands `'#,##0,"k"'`.
- Store percentages as fractions (0.125 with `0.0%`), not as 12.5.
- Column width is in characters. For autofit, set the width to the longest `len(str(value))` in the column plus 2, capped near 50.
- `ws.freeze_panes = "B2"` freezes row 1 and column A.
- Other charts: `LineChart`, `PieChart`, `ScatterChart` (needs `Series(values, xvalues)`). Charts reference cells, so they follow the data.

## openpyxl does not calculate

openpyxl stores the formula text only. A workbook saved by openpyxl has **no computed values** until a spreadsheet application opens and recalculates it. Consequences:

- Reading it back with `load_workbook(path, data_only=True)` gives `None` for every formula cell.
- Viewers that do not recalculate (previews, some mobile apps, pandas) show blanks or zeros.
- Errors such as `#REF!` are invisible until calculation happens.

Always run the helper after saving:

```
python scripts/recalc.py sales.xlsx                    # recalculates in place
python scripts/recalc.py sales.xlsx --output out.xlsx  # keeps the original
python scripts/recalc.py sales.xlsx --scan-only        # no LibreOffice; reads cached values only
```

It opens the workbook in LibreOffice headless with forced recalculation, saves it, then scans every cell and prints JSON:

```json
{"status": "errors_found", "total_formulas": 42, "total_errors": 2,
 "errors": {"#DIV/0!": {"count": 1, "locations": ["Sales!E5"]},
            "#REF!":   {"count": 1, "locations": ["Summary!B3"]}}}
```

Exit code 0 = clean, 1 = errors found, 2 = could not run (message explains why, including LibreOffice not being installed). If LibreOffice is absent, tell the user the formulas are unverified and uncalculated; do not report success.

Fixing errors: `#REF!` - reference to a deleted or out-of-range cell or sheet; `#DIV/0!` - add a zero guard; `#VALUE!` - text where a number is expected (often numbers stored as strings); `#NAME?` - misspelt function, missing `_xlfn.` prefix, or unquoted text; `#N/A` - lookup key not found, check key types and trailing spaces.

### The data_only caveat

`load_workbook(path, data_only=True)` returns cached values instead of formulas. **Saving a workbook loaded that way permanently replaces every formula with its last value.** Load with `data_only=True` only to read; open a second, normal handle to edit. Likewise `read_only=True` cannot be saved, and `keep_vba=True` is required to preserve macros in `.xlsm`.

## Editing existing workbooks

```python
from openpyxl import load_workbook
wb = load_workbook("model.xlsx")            # formulas preserved
ws = wb["Inputs"]
ws["B4"] = 0.07
wb.save("model_v2.xlsx")
```

- openpyxl keeps cell styles, formulas, merged cells, defined names and most conditional formatting. It can drop content it does not model: pivot tables, slicers, some chart types, form controls, sparklines. Check for these first and warn the user before saving over a file that has them.
- `ws.insert_rows` / `delete_rows` do **not** adjust formulas, charts, merged ranges or named ranges that refer to shifted cells. Prefer appending, or rewrite affected references yourself.
- New rows do not inherit formatting; copy `number_format`, `font`, `fill`, `border`, `alignment` from the row above (`copy(cell.font)`).

## pandas, CSV and TSV

```python
import pandas as pd
df = pd.read_csv("export.csv", dtype={"zip": str, "account_id": str}, parse_dates=["created"],
                 encoding="utf-8-sig")
tsv = pd.read_csv("export.tsv", sep="\t")
sheets = pd.read_excel("book.xlsx", sheet_name=None)        # dict of all sheets; values only

with pd.ExcelWriter("out.xlsx", engine="openpyxl") as xw:
    df.to_excel(xw, sheet_name="Data", index=False)
    ws = xw.sheets["Data"]                                   # openpyxl sheet: add formulas and formats here
    ws.freeze_panes = "A2"
df.to_csv("clean.csv", index=False, encoding="utf-8-sig")   # BOM so Excel reads UTF-8 correctly
```

- Force identifier columns to `str` so leading zeros and long digits survive (`00123`, 16-digit IDs).
- Unknown delimiter or encoding: `sep=None, engine="python"` sniffs the delimiter; try `utf-8-sig`, then `cp1252`. Semicolon files with decimal commas need `sep=";", decimal=","`.
- CSV holds no formulas, formats, widths or multiple sheets. When converting a workbook to CSV, export calculated values (after `recalc.py`) one sheet per file, and say what was lost.
- Text starting with `=`, `+`, `-` or `@` from untrusted data is treated as a formula by Excel. Write such cells as strings (`cell.data_type = "s"`) or prefix an apostrophe when exporting CSV for others.
- `pandas.read_excel` returns cached values, so it also sees nothing in an uncalculated file.
- Row limit is 1,048,576 per sheet; split or keep large data in CSV/Parquet.

## Rules

- Formulas for every derived number; inputs in labelled cells; no hard-coded results.
- Consistent formats per column; units in headers, not in cells.
- Header row bold and frozen; widths set so nothing shows `#####`.
- Sheet names 31 characters or fewer, without `[ ] : * ? / \`.
- Do not merge cells inside data ranges; it breaks sorting, filtering and pandas.
- Save edits to a new file unless the user asks to overwrite.
- Deliver only after `recalc.py` reports zero errors, or state clearly that it could not be run.
- If the same command fails three times, stop and report.

## Verify before delivering

1. `python scripts/recalc.py out.xlsx` - `status` must be `ok` and `total_formulas` must match the number you meant to write (zero formulas in a model means results were hard-coded).
2. Reopen with `load_workbook(path, data_only=True)` and print the key totals; compare against an independent calculation in pandas or plain Python.
3. Spot-check formulas at the first row, last row and total row for off-by-one ranges.
4. Look at it: `soffice --headless --convert-to pdf --outdir /tmp/xl out.xlsx`, then view the pages for `#####`, cut-off text, misplaced charts and unformatted numbers.
5. Remove temporary files.

## Output format

State: output path; sheets and what each contains; where the inputs are and which cells are formulas; the JSON summary line from `recalc.py` (`status`, `total_formulas`, `total_errors`); anything dropped or unverified.

## Pitfalls

- `ws.cell(row, column)` is 1-based; pandas `iloc` is 0-based and the header shifts rows by one more.
- A number written as a Python `str` becomes text: left-aligned, ignored by `SUM`.
- `ws.max_row` counts rows that only carry formatting; trim before building ranges.
- Conditional formatting formulas are relative to the top-left cell of the range and take no leading `=`.
- LibreOffice and Excel differ on a few functions; an `ok` from recalculation is strong evidence, not proof, for exotic functions.
- Recalculation rewrites the file through LibreOffice; features it does not support can change. Use `--output` when the source is a complex workbook.
- Excel stores 15 significant digits; longer numeric IDs must be text.
- Charts built from a range that includes the total row double the scale; exclude totals.
