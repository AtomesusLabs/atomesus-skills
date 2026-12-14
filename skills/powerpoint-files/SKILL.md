---
name: powerpoint-files
description: Creates and edits PowerPoint .pptx presentations with python-pptx. Use when the user asks to make slides, a deck, a pitch or a presentation as pptx, update an existing PowerPoint, add charts, tables, images or speaker notes to slides, or export slides to PDF or images.
license: Apache-2.0
metadata:
  author: Atomesus Research Labs
  version: "1.0.0"
---

# PowerPoint files

Build decks from real layouts and placeholders so they inherit the theme, stay editable, and hold up when rendered.

## Workflow

1. Read `.atomesusrules` or `AGENTS.md` first; brand rules, templates and output paths there take priority.
2. Get the content straight before coding: audience, the single message of the deck, and a slide outline where each slide has one idea and a title that states it. In Plan mode save the outline to `.atomesus/plans/`.
3. Choose the base: the user's template or existing deck (`Presentation("brand.pptx")`) if there is one; otherwise `Presentation()` and set the slide size to 16:9.
4. Check the library; if missing ask to run `pip install python-pptx` (import name `pptx`).
5. List the layouts and their placeholders (snippet below). Map each outlined slide to a layout.
6. Fill placeholders, add tables, charts, images and speaker notes.
7. Save, then render and inspect every slide ("Verify before delivering"). Fix and re-render until clean.
8. Report using the output format below.

## Layouts and placeholders

```python
from pptx import Presentation
from pptx.util import Inches, Pt

prs = Presentation()                       # or Presentation("template.pptx")
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)    # 16:9; the default file is 4:3 (see stretch note below)

for i, layout in enumerate(prs.slide_layouts):
    print(i, layout.name, [(p.placeholder_format.idx, p.placeholder_format.type, p.name)
                           for p in layout.placeholders])
```

In the default template: 0 Title Slide, 1 Title and Content, 2 Section Header, 3 Two Content, 5 Title Only, 6 Blank. Templates differ, so look layouts up by name, never by assumed index:

```python
def layout(prs, name):
    for l in prs.slide_layouts:
        if l.name == name:
            return l
    raise KeyError(f"layout {name!r} not found; available: {[l.name for l in prs.slide_layouts]}")

slide = prs.slides.add_slide(layout(prs, "Title Slide"))
slide.shapes.title.text = "Onboarding cut from 9 days to 3"
slide.placeholders[1].text = "Customer Success review - Q2"

slide = prs.slides.add_slide(layout(prs, "Title and Content"))
slide.shapes.title.text = "Three changes drove the improvement"
body = slide.placeholders[1].text_frame
body.text = "Self-serve account setup"
for text, level in (("Removed two manual approvals", 1), ("Guided data import", 0), ("Weekly office hours", 0)):
    p = body.add_paragraph()
    p.text, p.level = text, level

slide.notes_slide.notes_text_frame.text = "Mention the pilot ran with 40 accounts. Pause for questions."
prs.save("review.pptx")
```

- Address placeholders by `placeholder_format.idx` (`slide.placeholders[idx]`), not by position in the list.
- Placeholders inherit position, font, colour and bullets from the layout and master. Text boxes inherit nothing; use `slide.shapes.add_textbox` only when no layout fits (captions, callouts).
- Remove placeholders left empty, otherwise the rendering shows "Click to add text" in edit view and clutters the slide: `sp = ph._element; sp.getparent().remove(sp)`.
- Changing the slide size does not reflow layouts; shapes keep their absolute positions, so a widened 4:3 template leaves everything crowded to the left. Prefer a template with the right ratio. For the built-in default, stretch the master and layouts once, straight after setting the size and before adding slides:

```python
factor = prs.slide_width / Inches(10)          # 10 in is the original 4:3 width
boxes = [(s, s.left, s.top, s.width, s.height)   # read everything first: layouts inherit from the master
         for m in prs.slide_masters for holder in (m, *m.slide_layouts) for s in holder.placeholders]
for s, left, top, width, height in boxes:
    s.left, s.top, s.width, s.height = int(left * factor), top, int(width * factor), height
```

## Theme consistency

- Take fonts and colours from the theme. Do not set font names or RGB colours per run unless highlighting one thing.
- Use theme colours for shapes so a template change restyles everything: `shape.fill.solid(); shape.fill.fore_color.theme_color = MSO_THEME_COLOR.ACCENT_1` (`from pptx.enum.dml import MSO_THEME_COLOR`).
- A new look belongs in the template (slide master), not in per-slide overrides. If the user wants custom branding and has no template, define one small palette (dark, light, one accent) and two font sizes for body text, as constants at the top of the script, and use only those.
- Same layout for the same kind of slide; titles in the same place on every slide.

## Text fitting limits

python-pptx does not measure rendered text, and overflow is silent. Stay inside these budgets (16:9, default body placeholder):

| Element | Limit |
|---|---|
| Title | one line, about 60 characters; two lines at most |
| Bullets per slide | 3 to 5, at most 6 |
| Words per bullet | about 12; one line preferred, two at most |
| Nesting | 2 levels |
| Body font | 18 pt minimum, 24 pt typical; never below 14 pt for anything |
| Table | at most 6 rows by 5 columns at 14 pt or more |
| Text box | keep 0.5 in clear of every slide edge |

- Too much text means too many ideas: split the slide or move detail into speaker notes. Do not shrink the font to make it fit.
- `text_frame.word_wrap = True` on every text box you add. `MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE` only sets a flag that PowerPoint applies when the text is next edited; LibreOffice and python-pptx do not shrink it for you. `text_frame.fit_text(max_size=24)` computes a size up front but needs the font file available.
- Estimate before trusting: a line at 24 pt holds roughly 55 to 60 characters across a 12 in placeholder; a 5 in tall body holds about 9 lines at that size.

## Images

```python
pic = slide.shapes.add_picture("chart.png", Inches(7), Inches(1.6), width=Inches(5.5))   # height follows ratio
```

- Give width **or** height, never both, unless you computed both from the real aspect ratio (read it with Pillow).
- To fill a picture placeholder: `slide.placeholders[idx].insert_picture(path)`; it crops to the frame.
- Check `pic.left + pic.width <= prs.slide_width` and the same vertically.
- Use PNG or JPEG. SVG, WebP and animated GIF are not reliably supported; convert first. Downscale photos to about 1920 px wide to keep file size sane.

## Tables

```python
rows, cols = 4, 3
shape = slide.shapes.add_table(rows, cols, Inches(0.8), Inches(1.6), Inches(11.7), Inches(0.5) * rows)
table = shape.table
for c, head in enumerate(("Plan", "Seats", "Monthly cost")):
    table.cell(0, c).text = head
table.columns[0].width = Inches(5.7)
for r in range(rows):
    for c in range(cols):
        for p in table.cell(r, c).text_frame.paragraphs:
            p.font.size = Pt(16)
```

Right-align numeric columns (`p.alignment = PP_ALIGN.RIGHT`), keep the first row as header, and put anything bigger than the limits above in an appendix slide or a linked spreadsheet.

## Charts

```python
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION

chart_data = CategoryChartData()
chart_data.categories = ["Q1", "Q2", "Q3", "Q4"]
chart_data.add_series("2024", (4.1, 4.6, 5.0, 5.8))
chart_data.add_series("2025", (5.2, 5.9, 6.4, 7.1))

frame = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.8), Inches(1.6),
                               Inches(11.7), Inches(5.2), chart_data)
chart = frame.chart
chart.has_legend = True
chart.legend.position = XL_LEGEND_POSITION.BOTTOM
chart.legend.include_in_layout = False
chart.plots[0].has_data_labels = True
chart.plots[0].data_labels.number_format = '0.0'
chart.plots[0].data_labels.number_format_is_linked = False
```

- These are native charts: the data is embedded and the user can edit it in PowerPoint. Prefer them over pasted images of charts.
- Line: `XL_CHART_TYPE.LINE_MARKERS`; bar: `BAR_CLUSTERED`; pie: `PIE` (one series, at most 5 slices). Scatter uses `XyChartData` with `series.add_data_point(x, y)`.
- One chart per slide, and a title that states the takeaway ("Revenue grew 22% year on year"), not the axis names.
- Every series must have the same number of values as there are categories; use `None` for gaps.

## Speaker notes

`slide.notes_slide.notes_text_frame.text = "..."` creates the notes page on first access. Put the detail removed from the slide here: figures, sources, transitions. Read notes back the same way when summarising an existing deck.

## Editing an existing deck

- Inspect first: for each slide print the layout name and each shape's `shape_type`, `name`, `has_text_frame` and text.
- Edit text at run level (`paragraph.runs[0].text = ...`) to keep formatting; `text_frame.text = ...` resets it.
- Replace chart data in place with `chart.replace_data(chart_data)`.
- There is no public API to delete, duplicate or reorder slides. Deleting and reordering work through `prs.slides._sldIdLst` (remove or re-insert the `sldId` element, and drop the relationship with `prs.part.drop_rel(rId)` when deleting). Duplication is unreliable for slides with charts or media; rebuild the slide from its layout instead.
- Save to a new file name.

## Export for visual QA

```
soffice --headless --convert-to pdf --outdir out/ review.pptx
pdftoppm -png -r 50 out/review.pdf out/slide        # one PNG per slide (poppler)
```

- The binary may be named `libreoffice`; on macOS use `/Applications/LibreOffice.app/Contents/MacOS/soffice`. If it is not installed, say that visual QA could not be done and ask whether to install it.
- Confirm the PDF exists after the command; do not rely on the exit code alone.
- `--convert-to png` exports only the first slide; go through PDF for the full deck.
- Rendering uses fonts installed on this machine, so line breaks can differ slightly from PowerPoint. Leave slack rather than fitting text to the last character.

## Design checklist

- [ ] One idea per slide; the title is a full statement of it.
- [ ] Titles stay on one line and sit in the same position throughout.
- [ ] No more than 5 bullets; no paragraph-length bullets; body text 18 pt or larger.
- [ ] One font family, one accent colour, consistent alignment and margins.
- [ ] Text contrasts strongly with its background, including over images.
- [ ] Every chart has labelled units and a takeaway title; no 3D or decorative effects.
- [ ] Images are sharp, undistorted, and inside the slide bounds.
- [ ] No empty placeholders, no template sample text, no leftover "Click to add" boxes.
- [ ] Opening slide, clear sections, and a closing slide with the ask or next steps.
- [ ] Numbers on slides match the source data.

## Rules

- Use layouts and placeholders before free-floating shapes.
- Split content instead of shrinking text.
- Keep detail in notes; keep slides scannable in five seconds.
- Do not change the template's master or theme unless asked.
- Save edits to a new file; never overwrite the user's deck without being told to.
- If a command fails three times, stop and report.

## Verify before delivering

1. Reopen with `Presentation(path)` and print slide count plus each title; compare with the outline. Flag slides with no title.
2. Check programmatically: every shape lies inside the slide (`left >= 0`, `top >= 0`, `left + width <= slide_width`, `top + height <= slide_height`); no placeholder is empty; bullet and character counts respect the limits table.
3. Export to PDF and PNG as above and look at **every** slide image: text overflowing or overlapping, clipped tables, charts with unreadable labels, low contrast, stray empty boxes.
4. Fix, re-export, and look again. One clean pass over all slides is required before delivery.
5. Delete the scratch PDF and PNGs unless the user wants them.

## Output format

State: output path; slide count and slide size; a numbered list of slide titles; what was verified (reopened, rendered, slides inspected) and any issues left; follow-ups for the user (fonts to install, data to confirm).

## Pitfalls

- `Presentation()` is 4:3 by default; set 16:9 before adding slides, not after.
- Layout indexes differ between templates; index 1 is not always "Title and Content".
- `slide.shapes.title` is `None` on layouts without a title placeholder.
- EMU integers everywhere: always wrap measurements in `Inches`, `Cm` or `Pt`.
- Setting `text_frame.text` on a placeholder keeps layout formatting, but adding runs with explicit fonts overrides the theme and drifts from the rest of the deck.
- Auto-shrink flags do nothing until the file is edited in PowerPoint; rendered output shows the overflow.
- Chart colours come from the theme; hard-coding series colours breaks when the template changes.
- Large embedded images inflate the file; resize before inserting.
- `.ppt` (legacy) cannot be opened; convert with `soffice --headless --convert-to pptx old.ppt` first.
