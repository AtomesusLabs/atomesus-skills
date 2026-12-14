---
name: pdf-files
description: Creates, reads and manipulates PDF files with Python. Use when the user asks to generate a PDF report or invoice, merge or combine PDFs, split or rotate pages, extract text or tables from a PDF, fill a PDF form, read PDF metadata, or OCR a scanned PDF.
license: Apache-2.0
metadata:
  author: Atomesus Research Labs
  version: "1.0.0"
---

# PDF files

Produce and process PDF documents with the right library for each job, and prove the result is correct before handing it over.

## Workflow

1. Read `.atomesusrules` or `AGENTS.md` first. Project rules about output folders, fonts, branding or dependencies override this skill.
2. Classify the task and pick the tool:

   | Task | Tool |
   |---|---|
   | Build a new PDF (report, invoice, letter) | `reportlab` |
   | Merge, split, rotate, reorder, crop, encrypt, metadata | `pypdf` |
   | Fill or read form fields | `pypdf` |
   | Extract text with layout, or tables | `pdfplumber` |
   | Scanned pages with no text layer | `pytesseract` + `pdf2image` |
   | Quick merge / split / text / info from the terminal | `scripts/pdf_tools.py` |

3. Inspect any input PDF before touching it: `python scripts/pdf_tools.py info input.pdf`. Note page count, page sizes, rotation, encryption, form field count and whether page 1 has a text layer.
4. Check libraries are importable. If one is missing, ask to run `pip install reportlab pypdf pdfplumber` (add `pytesseract pdf2image` only for OCR). The agent asks permission before terminal commands; batch installs into one command.
5. Write to a new output path. Never overwrite the user's source PDF unless they asked for that.
6. Run the "Verify before delivering" steps, then report using the output format below.

## Helper script

`scripts/pdf_tools.py` needs only `pypdf` (it uses `pdfplumber` for text when present). Page numbers are 1-based, ranges inclusive, `7-` means "7 to the end".

```
python scripts/pdf_tools.py info report.pdf
python scripts/pdf_tools.py merge out.pdf cover.pdf body.pdf appendix.pdf
python scripts/pdf_tools.py split report.pdf parts/                  # one file per page
python scripts/pdf_tools.py split report.pdf parts/ --ranges 1-3,4,7-
python scripts/pdf_tools.py extract-text report.pdf --pages 2-5 --layout --out text.txt
python scripts/pdf_tools.py --password secret info locked.pdf
```

`extract-text` warns on stderr when it finds no text at all; treat that as "scanned, needs OCR".

## Creating PDFs with reportlab

Use Platypus (flowables) for anything that spans pages; it handles wrapping and page breaks. Use the raw `canvas` only for fixed-position output such as labels or certificates.

```python
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

styles = getSampleStyleSheet()
doc = SimpleDocTemplate("report.pdf", pagesize=A4, leftMargin=20*mm, rightMargin=20*mm,
                        topMargin=20*mm, bottomMargin=20*mm, title="Quarterly report", author="Finance")

def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(A4[0] - 20*mm, 12*mm, f"Page {doc.page}")
    canvas.restoreState()

rows = [["Region", "Units", "Revenue"], ["North", "120", "4,800.00"], ["South", "95", "3,610.00"]]
table = Table(rows, colWidths=[70*mm, 40*mm, 50*mm], repeatRows=1)
table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3A5F")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
    ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
]))
story = [Paragraph("Quarterly report", styles["Title"]),
         Paragraph("Sales rose in both regions.", styles["BodyText"]),
         Spacer(1, 6*mm), table, PageBreak(),
         Paragraph("Appendix", styles["Heading1"])]
doc.build(story, onFirstPage=footer, onLaterPages=footer)
```

- `Paragraph` text is mini-markup: escape `&`, `<`, `>` in user data (`xml.sax.saxutils.escape`), and use `<b>`, `<i>`, `<br/>`, `<sub>`, `<super>` for inline formatting.
- Wrap long table cell text in `Paragraph` objects, otherwise the cell will not wrap and will overflow.
- Set `repeatRows=1` so header rows repeat on every page of a long table.
- The 14 built-in fonts cover Latin-1 only. For other scripts or symbols register a TrueType font:
  `pdfmetrics.registerFont(TTFont("Body", "/path/to/NotoSans-Regular.ttf"))` and use that name in styles.
- Insert images with `Image(path, width=..., height=...)` and keep the aspect ratio by computing one dimension from the other.

## Editing with pypdf

```python
from pypdf import PdfReader, PdfWriter

reader = PdfReader("in.pdf")
writer = PdfWriter()
for i, page in enumerate(reader.pages):
    if i == 0:
        page.rotate(90)            # clockwise, multiples of 90 only
    writer.add_page(page)
writer.add_metadata({"/Title": "Final", "/Author": "Ops"})
writer.encrypt("user-password")   # optional
with open("out.pdf", "wb") as fh:
    writer.write(fh)
```

- Reorder or drop pages by choosing which `reader.pages[i]` to add.
- Stamp or watermark: `page.merge_page(stamp_reader.pages[0])` before `add_page`.
- Encrypted input: `reader.decrypt(password)` and check the return value is non-zero.

### Forms

```python
from pypdf import PdfReader, PdfWriter

reader = PdfReader("form.pdf")
print({k: (v.get("/FT"), v.get("/V")) for k, v in (reader.get_fields() or {}).items()})

writer = PdfWriter()
writer.append(reader)
for page in writer.pages:
    writer.update_page_form_field_values(page, {"full_name": "Ada Park", "agree": "/Yes"},
                                         auto_regenerate=False)
writer.set_need_appearances_writer(True)
with open("filled.pdf", "wb") as fh:
    writer.write(fh)
```

- List the field names first; they rarely match the visible labels.
- Checkboxes and radio buttons take the field's "on" state name (often `/Yes`, `/On` or `/1`). Read it from the widget's `/AP` `/N` keys rather than guessing.
- If `get_fields()` returns nothing, the PDF is a flat form. Overlay text instead: draw the values on a blank reportlab canvas of the same page size and `merge_page` it on top.

## Extracting text and tables with pdfplumber

```python
import pdfplumber

with pdfplumber.open("statement.pdf") as pdf:
    for page in pdf.pages:
        text = page.extract_text() or ""
        for table in page.extract_tables():
            header, *body = table        # list of rows; cells may be None
```

- For tables without ruling lines pass `table_settings={"vertical_strategy": "text", "horizontal_strategy": "text"}`.
- Restrict noisy pages with `page.crop((x0, top, x1, bottom))` before extracting.
- Tables that continue across pages come back as separate tables; drop repeated headers and concatenate.
- Clean cells (`None`, embedded newlines, thousands separators) before loading into pandas.

## Scanned PDFs (OCR)

A page that yields empty text is an image. OCR needs the `tesseract` binary and `poppler` on the system in addition to `pip install pytesseract pdf2image`.

```python
from pdf2image import convert_from_path
import pytesseract

pages = convert_from_path("scan.pdf", dpi=300)
text = "\n\n".join(pytesseract.image_to_string(img, lang="eng") for img in pages)
```

Use 300 dpi, pass the correct `lang` code, and tell the user OCR output can contain misreads, especially in numbers. To produce a searchable PDF use `pytesseract.image_to_pdf_or_hocr(img, extension="pdf")` per page and merge the results.

## Rules

- Keep the source file untouched; write results beside it or where project rules say.
- Use 1-based page numbers when talking to the user and 0-based indexes only inside code.
- Set document metadata (title, author) on every PDF created.
- Do not hard-code absolute font paths that exist only on one machine; locate fonts or ship them with the project.
- Never claim text was extracted from a scan without running OCR.
- Never print or log passwords supplied for encrypted files.
- If the same command fails three times, stop and report the error instead of retrying variations.

## Verify before delivering

1. `python scripts/pdf_tools.py info out.pdf` - confirm it opens, the page count is what you intended, and page sizes and rotation are right.
2. `python scripts/pdf_tools.py extract-text out.pdf --pages 1` - confirm the expected text is present and characters are not replaced by boxes or blanks.
3. Render pages to images and look at them: `pdftoppm -png -r 60 out.pdf /tmp/check` (poppler) or `convert_from_path`. Check for clipped tables, overlapping text, orphan headings at page bottoms, and empty trailing pages.
4. For merges, check `sum(input pages) == output pages`. For splits, check the parts add back up.
5. For forms, reopen the filled file and compare `get_fields()` values with what was requested.
6. Delete scratch images and temporary files.

## Output format

Report in this order: output path(s); page count and page size; what was done (one line per operation); verification performed and its result; anything the user must know (OCR uncertainty, fields that could not be filled, fonts substituted).

## Pitfalls

- Text extraction returns reading order as stored, not as seen; multi-column pages may interleave. Use `--layout` or crop per column.
- A PDF can have a text layer that is garbage (bad font encoding). If extracted text is unreadable, fall back to OCR.
- `page.rotate()` changes the rotation flag; `mediabox` dimensions stay the same. Account for rotation when overlaying content.
- Merging forms from several files can collide on field names; rename fields or flatten first.
- pypdf does not re-render appearance streams. Without the need-appearances flag some viewers show filled fields as empty.
- reportlab silently drops glyphs missing from the font. Any non-Latin text needs a registered TrueType font.
- A flowable taller than the page frame raises a `LayoutError`; split the content or shrink the image.
- Coordinates are in points (1/72 inch) with the origin at the bottom-left in reportlab and pypdf, but pdfplumber measures `top` from the top edge.
- Large scans at 300 dpi consume a lot of memory; convert page ranges in batches with `first_page` / `last_page`.
