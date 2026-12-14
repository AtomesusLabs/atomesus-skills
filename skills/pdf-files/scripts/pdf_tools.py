#!/usr/bin/env python3
"""Small PDF utility CLI for the pdf-files skill.

Commands:
  merge         pdf_tools.py merge OUT.pdf A.pdf B.pdf [...]
  split         pdf_tools.py split IN.pdf OUT_DIR [--ranges 1-3,4,7-]
  extract-text  pdf_tools.py extract-text IN.pdf [--pages 1-3] [--out FILE] [--layout]
  info          pdf_tools.py info IN.pdf            (prints JSON)

Page numbers are 1-based and ranges are inclusive. "7-" means page 7 to the end.
Requires: pip install pypdf   (pdfplumber is used for text when installed)
"""
import argparse
import json
import sys
from pathlib import Path

try:
    from pypdf import PdfReader, PdfWriter
except ImportError:
    sys.exit("error: pypdf is not installed. Run: pip install pypdf")


def fail(msg):
    sys.exit(f"error: {msg}")


def open_reader(path, password=None):
    p = Path(path)
    if not p.is_file():
        fail(f"file not found: {path}")
    try:
        reader = PdfReader(str(p))
    except Exception as exc:  # corrupt or not a PDF
        fail(f"cannot read {path}: {exc}")
    if reader.is_encrypted:
        if not reader.decrypt(password or ""):
            fail(f"{path} is encrypted; pass --password")
    return reader


def parse_ranges(spec, total):
    """Turn '1-3,5,7-' into a list of (start, end) 1-based inclusive tuples."""
    out = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            if "-" in part:
                a, b = part.split("-", 1)
                start = int(a) if a else 1
                end = int(b) if b else total
            else:
                start = end = int(part)
        except ValueError:
            fail(f"bad page range: {part!r}")
        if start < 1 or end > total or start > end:
            fail(f"page range {part!r} is outside 1-{total}")
        out.append((start, end))
    if not out:
        fail("no page ranges given")
    return out


def cmd_merge(args):
    writer = PdfWriter()
    total = 0
    for src in args.inputs:
        reader = open_reader(src, args.password)
        for page in reader.pages:
            writer.add_page(page)
        total += len(reader.pages)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "wb") as fh:
        writer.write(fh)
    print(f"wrote {out} ({total} pages from {len(args.inputs)} files)")


def cmd_split(args):
    reader = open_reader(args.input, args.password)
    total = len(reader.pages)
    ranges = parse_ranges(args.ranges, total) if args.ranges else [(i, i) for i in range(1, total + 1)]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = Path(args.input).stem
    width = len(str(total))
    for start, end in ranges:
        writer = PdfWriter()
        for i in range(start - 1, end):
            writer.add_page(reader.pages[i])
        label = f"{start:0{width}d}" if start == end else f"{start:0{width}d}-{end:0{width}d}"
        target = out_dir / f"{stem}_p{label}.pdf"
        with open(target, "wb") as fh:
            writer.write(fh)
        print(f"wrote {target} ({end - start + 1} pages)")


def cmd_extract_text(args):
    reader = open_reader(args.input, args.password)
    total = len(reader.pages)
    ranges = parse_ranges(args.pages, total) if args.pages else [(1, total)]
    wanted = [i for s, e in ranges for i in range(s, e + 1)]
    chunks = []
    plumber = None
    if not args.password:
        try:
            import pdfplumber
            plumber = pdfplumber.open(args.input)
        except ImportError:
            plumber = None
        except Exception:
            plumber = None
    try:
        for n in wanted:
            if plumber is not None:
                text = plumber.pages[n - 1].extract_text(layout=args.layout) or ""
            else:
                mode = "layout" if args.layout else "plain"
                text = reader.pages[n - 1].extract_text(extraction_mode=mode) or ""
            chunks.append(f"--- page {n} ---\n{text.rstrip()}\n")
    finally:
        if plumber is not None:
            plumber.close()
    result = "\n".join(chunks)
    chars = sum(len(c.split("\n", 1)[1].strip()) for c in chunks)
    if args.out:
        Path(args.out).write_text(result, encoding="utf-8")
        print(f"wrote {args.out} ({len(wanted)} pages, {chars} characters)")
    else:
        sys.stdout.write(result)
    if chars == 0:
        print("warning: no text layer found; the PDF is probably scanned. Use OCR.", file=sys.stderr)


def cmd_info(args):
    reader = open_reader(args.input, args.password)
    meta = reader.metadata or {}
    sizes = []
    for page in reader.pages:
        box = page.mediabox
        sizes.append((round(float(box.width), 1), round(float(box.height), 1), page.get("/Rotate", 0) or 0))
    unique = sorted(set(sizes))
    try:
        fields = reader.get_fields() or {}
    except Exception:
        fields = {}
    sample = reader.pages[0].extract_text() if reader.pages else ""
    report = {
        "file": str(args.input),
        "bytes": Path(args.input).stat().st_size,
        "pages": len(reader.pages),
        "encrypted": bool(reader.is_encrypted),
        "page_sizes_pt": [{"width": w, "height": h, "rotate": r, "count": sizes.count((w, h, r))} for w, h, r in unique],
        "form_fields": len(fields),
        "first_page_has_text": bool((sample or "").strip()),
        "metadata": {str(k).lstrip("/"): str(v) for k, v in meta.items()},
    }
    print(json.dumps(report, indent=2))


def main():
    parser = argparse.ArgumentParser(description="Merge, split, inspect and extract text from PDF files.")
    parser.add_argument("--password", help="password for encrypted input files")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("merge", help="join PDFs in the order given")
    p.add_argument("output")
    p.add_argument("inputs", nargs="+")
    p.set_defaults(func=cmd_merge)

    p = sub.add_parser("split", help="one file per page, or one per range")
    p.add_argument("input")
    p.add_argument("out_dir")
    p.add_argument("--ranges", help="e.g. 1-3,4,7-  (default: every page separately)")
    p.set_defaults(func=cmd_split)

    p = sub.add_parser("extract-text", help="print or save the text layer")
    p.add_argument("input")
    p.add_argument("--pages", help="e.g. 1-3,8 (default: all)")
    p.add_argument("--out", help="write to this file instead of stdout")
    p.add_argument("--layout", action="store_true", help="keep horizontal spacing (columns, tables)")
    p.set_defaults(func=cmd_extract_text)

    p = sub.add_parser("info", help="page count, sizes, metadata, form fields as JSON")
    p.add_argument("input")
    p.set_defaults(func=cmd_info)

    args = parser.parse_args()
    if args.command == "merge" and Path(args.output).resolve() in {Path(i).resolve() for i in args.inputs}:
        fail("output path must differ from every input path")
    args.func(args)


if __name__ == "__main__":
    main()
