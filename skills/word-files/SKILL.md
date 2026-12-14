---
name: word-files
description: Creates and edits Microsoft Word .docx documents with python-docx. Use when the user asks to write a Word document, report, letter, memo or contract as .docx, edit or update an existing docx, find and replace text in a Word file, add tables, images, headers, footers or page breaks, or convert a docx to PDF.
license: Apache-2.0
metadata:
  author: Atomesus Research Labs
  version: "1.0.0"
---

# Word files

Build and modify .docx documents so they open cleanly in Word, keep real structure (styles, not manual formatting), and survive a visual check.

## Workflow

1. Read `.atomesusrules` or `AGENTS.md` first; follow any rules on templates, fonts, naming or output folders.
2. Decide the mode:
   - **New document**: start from the user's template if one exists (`Document("template.docx")`), otherwise `Document()`.
   - **Edit existing**: open the file, change only what was asked, save under a new name unless told to overwrite.
3. Check the library: `python -c "import docx"`. If missing, ask to run `pip install python-docx` (the import name is `docx`, the package name is `python-docx`).
4. For an existing file, inspect before editing: list paragraphs with their style names, count tables and sections, and note headers and footers. Do not guess the structure.
5. Write the content using built-in styles. Set page setup and document properties.
6. Save, then run "Verify before delivering".
7. Report using the output format below.

## Creating a document

```python
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.shared import Cm, Pt

doc = Document()
doc.core_properties.title = "Project status"
doc.core_properties.author = "Delivery team"

section = doc.sections[0]
section.page_width, section.page_height = Cm(21.0), Cm(29.7)      # A4; default template is Letter
section.left_margin = section.right_margin = Cm(2.5)

normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(11)

doc.add_heading("Project status", level=0)          # Title style
doc.add_heading("Summary", level=1)                 # Heading 1
p = doc.add_paragraph("Delivery is ")
p.add_run("on track").bold = True
p.add_run(" for the March release.")

doc.add_paragraph("Backend API complete", style="List Bullet")
doc.add_paragraph("Load testing in progress", style="List Bullet")
doc.add_paragraph("Freeze scope", style="List Number")
doc.add_paragraph("Run regression", style="List Number")

table = doc.add_table(rows=1, cols=3)
table.style = "Light Grid Accent 1"
table.alignment = WD_TABLE_ALIGNMENT.CENTER
for cell, text in zip(table.rows[0].cells, ("Milestone", "Owner", "Due")):
    cell.text = text
for row in (("Beta", "Kim", "2 Mar"), ("Launch", "Ortiz", "30 Mar")):
    cells = table.add_row().cells
    for cell, text in zip(cells, row):
        cell.text = text

doc.add_page_break()
doc.add_heading("Architecture", level=1)
doc.add_picture("diagram.png", width=Cm(15))        # give width only; height keeps the ratio
doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

header = section.header.paragraphs[0]
header.text = "Project status - internal"
footer = section.footer.paragraphs[0]
footer.text = "Delivery team"
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER

doc.save("status.docx")
```

### Structure notes

- **Headings**: `add_heading(text, level)` with level 1-9 maps to the built-in `Heading N` styles; level 0 is `Title`. Real heading styles drive the navigation pane and any table of contents. Never fake a heading with bold large text.
- **Lists**: use `List Bullet`, `List Number` and their `... 2` / `... 3` variants for nesting. Do not type "-" or "1." by hand. Every `List Number` paragraph in the default template shares one sequence; restarting numbering requires a new numbering instance in the XML, so prefer separate headings between numbered lists or tell the user about the limit.
- **Tables**: set a table style for borders (the default has none). Set widths per cell (`cell.width = Cm(4)`) in every row, because Word ignores column-level widths. Merge with `a.merge(b)`. Mark a repeating header row by adding `w:tblHeader` to the row properties when tables span pages.
- **Page breaks**: `doc.add_page_break()` or `run.add_break(WD_BREAK.PAGE)`. To keep a heading with its body use `paragraph.paragraph_format.keep_with_next = True` instead of blank lines.
- **Sections**: `doc.add_section()` starts a new section for a different orientation or header. For landscape set `orientation = WD_ORIENT.LANDSCAPE` and also swap `page_width` and `page_height`.
- **Headers and footers**: each section has its own; new sections inherit until `is_linked_to_previous = False`. For a different first page set `section.different_first_page_header_footer = True` and fill `section.first_page_header`.
- **Images**: PNG or JPEG. Keep width inside the text area (page width minus margins). Place inside a table cell with `cell.paragraphs[0].add_run().add_picture(...)`.
- **Page numbers and table of contents** are fields that Word computes. python-docx has no API for them; insert a field code through XML (`w:fldSimple` with `PAGE` or `TOC \o "1-3"`) and tell the user to press F9 / "Update field" in Word, or convert through LibreOffice, which fills page numbers on export.

## Editing an existing document

```python
from docx import Document

doc = Document("contract.docx")
for i, p in enumerate(doc.paragraphs):
    print(i, p.style.name, repr(p.text[:60]))
```

- Change text at the **run** level. Assigning `paragraph.text = "..."` deletes every run and with them bold, italics, colours, links and font changes.
- To insert next to existing content, use `paragraph.insert_paragraph_before(text, style=...)`. There is no "insert after"; insert before the following paragraph.
- To delete a paragraph: `el = p._element; el.getparent().remove(el)`.
- Copy the formatting of neighbours: reuse `p.style` and, for runs, `run.style`, `run.bold`, `run.font.size`, `run.font.name` from an adjacent run.
- Text also lives outside `doc.paragraphs`: in table cells (including nested tables), headers, footers, text boxes, footnotes and comments. Walk all of them when a change must be document-wide.
- Tracked changes, comments and content controls are not modelled by python-docx. If the file has them, say so and avoid rewriting the affected paragraphs wholesale.

### Find and replace across runs

Word splits visible text into many runs (spell-check marks, formatting changes, edit history). The phrase `{{client_name}}` may be stored as `{{`, `client_`, `name}}`, so searching each run separately misses it. Search the joined paragraph text, then write the result back into the runs that held the match:

```python
def replace_in_paragraph(paragraph, old, new):
    count = 0
    while True:
        runs = paragraph.runs
        full = "".join(r.text for r in runs)
        start = full.find(old)
        if start < 0:
            return count
        end, pos, first = start + len(old), 0, True
        for run in runs:
            r_start, r_end = pos, pos + len(run.text)
            pos = r_end
            if r_end <= start or r_start >= end:
                continue
            head = run.text[: max(start - r_start, 0)]
            tail = run.text[max(end - r_start, 0):]
            run.text = head + (new if first else "") + tail
            first = False
        count += 1
        if old in new:          # avoid an endless loop
            return count

def iter_paragraphs(doc):
    def from_container(container):
        yield from container.paragraphs
        for table in container.tables:
            for row in table.rows:
                for cell in row.cells:
                    yield from from_container(cell)
    yield from from_container(doc)
    for section in doc.sections:
        for part in (section.header, section.footer, section.first_page_header, section.first_page_footer):
            yield from from_container(part)

total = sum(replace_in_paragraph(p, "{{client_name}}", "Northwind Ltd") for p in iter_paragraphs(doc))
doc.save("contract_filled.docx")
```

The replacement takes the formatting of the first run of the match. Report `total`; zero replacements means the text was not found, which is a failure to surface, not a success. Merged cells are returned once per grid position, so a paragraph can be visited twice; the second visit finds nothing and is harmless.

## Converting to PDF

```
soffice --headless --convert-to pdf --outdir out/ status.docx
```

- The binary may be `soffice` or `libreoffice`; on macOS it is `/Applications/LibreOffice.app/Contents/MacOS/soffice`. If it is absent, say so and ask whether to install it; do not pretend the conversion ran.
- Output goes to `--outdir` with the same base name. Check the exit code **and** that the PDF exists; a failed conversion can still exit 0.
- Only one instance per user profile can run. For parallel or sandboxed runs add `-env:UserInstallation=file:///tmp/lo_profile_$$`.
- Fonts missing on the machine are substituted, which shifts line and page breaks. Mention it if the layout matters.
- Old `.doc` files: convert first with `soffice --headless --convert-to docx file.doc`, then edit.

## Rules

- Use built-in styles for headings, lists, captions and quotes. Change a style once instead of formatting each paragraph.
- Set paper size explicitly (the default template is US Letter) to match the user's locale or template.
- One blank document, one font family for body text, at most one more for headings.
- Use `Cm`, `Mm`, `Inches` or `Pt` for every measurement; bare integers are EMU and produce microscopic values.
- Do not use empty paragraphs for spacing; set `paragraph_format.space_before` / `space_after`.
- Preserve the original file when editing; save to a new path and state both paths.
- Fill document properties (title, author). Remove template placeholder text.
- If a command fails three times, stop and report the error.

## Verify before delivering

1. Reopen the saved file with `Document(path)`; an exception means the package is corrupt.
2. Print the outline (`style.name` and text of each heading) and confirm it matches the requested structure. Confirm table row and column counts.
3. Search the full text for leftovers: `{{`, `TODO`, `Lorem`, `XXX`, and the old strings that should have been replaced.
4. Convert to PDF with the command above and inspect the pages (render with `pdftoppm -png -r 60 out/status.pdf /tmp/page` and view them). Check page count, tables cut by the margin, images overflowing, headings stranded at the bottom of a page, header and footer on every page.
5. Fix problems and repeat from step 1. Remove scratch PDFs and images unless the user wants them.

## Output format

State: output path (and source path when editing); what was created or changed, as a short list; number of replacements or edits made; verification done (reopened, converted to PDF, pages checked); limits the user should know about (fields that need updating in Word, substituted fonts, untouched tracked changes).

## Pitfalls

- `Document()` cannot open `.doc`, `.rtf` or `.odt`; convert first.
- Style names are the English built-in names (`Heading 1`, `List Bullet`) even in localised Word. A custom template may lack them; a missing style raises `KeyError`, so list `doc.styles` first.
- `cell.text = ...` and `paragraph.text = ...` flatten formatting to a single run.
- `doc.paragraphs` skips tables; `doc.tables` skips nested tables. Use a recursive walk.
- Setting an East Asian font needs `rPr.rFonts` `w:eastAsia` set through XML in addition to `font.name`.
- Hyperlinks are separate XML elements; run-level edits do not see their text in older python-docx versions.
- `add_picture` without a width uses the image's DPI metadata and can produce a page-wide or tiny image.
- A table of contents inserted as a field is empty until fields are updated; never describe it as populated.
- Autofit tables can ignore explicit widths; set `table.autofit = False` when widths matter.
