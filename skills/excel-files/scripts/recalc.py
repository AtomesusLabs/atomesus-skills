#!/usr/bin/env python3
"""Recalculate a workbook with LibreOffice headless, then scan it for formula errors.

Usage:
  recalc.py BOOK.xlsx                 recalculate in place, print JSON report
  recalc.py BOOK.xlsx --output X.xlsx keep the original, write the result to X.xlsx
  recalc.py BOOK.xlsx --scan-only     skip LibreOffice, only scan cached values
  recalc.py BOOK.xlsx --timeout 180

Exit codes: 0 = clean, 1 = formula errors found, 2 = could not run.
Requires: pip install openpyxl, plus LibreOffice (soffice) on PATH for recalculation.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ERRORS = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!")
FILTERS = {".xlsx": "Calc MS Excel 2007 XML", ".xlsm": "Calc MS Excel 2007 VBA XML"}
MAX_LOCATIONS = 50

# Forces LibreOffice to recompute every formula on load instead of trusting cached values.
PROFILE_XCU = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="OOXMLRecalcMode" oor:op="fuse"><value>0</value></prop></item>
<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="ODFRecalcMode" oor:op="fuse"><value>0</value></prop></item>
</oor:items>
"""


def stop(message, code=2):
    print(json.dumps({"status": "failed", "message": message}, indent=2))
    sys.exit(code)


def find_soffice():
    for name in ("soffice", "libreoffice"):
        found = shutil.which(name)
        if found:
            return found
    for candidate in (
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        "/usr/lib/libreoffice/program/soffice",
        "/opt/libreoffice/program/soffice",
        r"C:\Program Files\LibreOffice\program\soffice.exe",
    ):
        if os.path.isfile(candidate):
            return candidate
    return None


def recalculate(src, dest, timeout):
    soffice = find_soffice()
    if not soffice:
        stop("LibreOffice not found (no 'soffice' on PATH). Install it, e.g. 'apt-get install libreoffice-calc' "
             "or 'brew install --cask libreoffice', or rerun with --scan-only.")
    with tempfile.TemporaryDirectory(prefix="recalc_") as tmp:
        tmp = Path(tmp)
        profile = tmp / "profile"
        (profile / "user").mkdir(parents=True)
        (profile / "user" / "registrymodifications.xcu").write_text(PROFILE_XCU, encoding="utf-8")
        work_in = tmp / "in"
        work_out = tmp / "out"
        work_in.mkdir()
        work_out.mkdir()
        staged = work_in / src.name
        shutil.copy2(src, staged)
        cmd = [
            soffice, "--headless", "--norestore", "--nolockcheck",
            f"-env:UserInstallation={profile.as_uri()}",
            "--convert-to", f"{src.suffix.lstrip('.').lower()}:{FILTERS[src.suffix.lower()]}",
            "--outdir", str(work_out), str(staged),
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            stop(f"LibreOffice did not finish within {timeout}s. Raise --timeout or check for a stuck soffice process.")
        except OSError as exc:
            stop(f"could not start LibreOffice: {exc}")
        produced = work_out / src.name
        if not produced.is_file():
            detail = (proc.stderr or proc.stdout or "no output").strip()[-500:]
            stop(f"LibreOffice produced no file (exit {proc.returncode}): {detail}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(produced, dest)


def scan(path):
    try:
        from openpyxl import load_workbook
    except ImportError:
        stop("openpyxl is not installed. Run: pip install openpyxl")
    keep_vba = path.suffix.lower() == ".xlsm"
    formulas = load_workbook(path, keep_vba=keep_vba)           # formula text
    values = load_workbook(path, data_only=True, keep_vba=keep_vba)  # cached results
    found = {}
    total_formulas = 0
    uncached = []
    for ws in formulas.worksheets:
        vs = values[ws.title]
        for row in ws.iter_rows():
            for cell in row:
                is_formula = cell.data_type == "f"
                if is_formula:
                    total_formulas += 1
                cached = vs[cell.coordinate].value
                ref = f"{ws.title}!{cell.coordinate}"
                if is_formula and cached is None:
                    uncached.append(ref)
                if isinstance(cached, str):
                    for err in ERRORS:
                        if cached.startswith(err):
                            found.setdefault(err, []).append(ref)
                            break
    return total_formulas, found, uncached, [ws.title for ws in formulas.worksheets]


def main():
    ap = argparse.ArgumentParser(description="Recalculate a workbook and report formula errors as JSON.")
    ap.add_argument("workbook")
    ap.add_argument("--output", help="write the recalculated copy here (default: overwrite the input)")
    ap.add_argument("--scan-only", action="store_true", help="do not run LibreOffice")
    ap.add_argument("--timeout", type=int, default=120, help="seconds to wait for LibreOffice (default 120)")
    args = ap.parse_args()

    src = Path(args.workbook)
    if not src.is_file():
        stop(f"file not found: {src}")
    if src.suffix.lower() not in FILTERS:
        stop(f"unsupported extension {src.suffix!r}; expected .xlsx or .xlsm")
    target = Path(args.output) if args.output else src

    if args.scan_only:
        target = src
    else:
        recalculate(src, target, args.timeout)

    total, found, uncached, sheets = scan(target)
    error_count = sum(len(v) for v in found.values())
    report = {
        "status": "errors_found" if error_count else "ok",
        "file": str(target),
        "recalculated": not args.scan_only,
        "sheets": sheets,
        "total_formulas": total,
        "total_errors": error_count,
        "errors": {
            err: {"count": len(refs), "locations": refs[:MAX_LOCATIONS]} for err, refs in sorted(found.items())
        },
    }
    if uncached:
        report["formulas_without_cached_value"] = {"count": len(uncached), "locations": uncached[:MAX_LOCATIONS]}
        if args.scan_only:
            report["note"] = "Some formulas have no cached value; run without --scan-only to calculate them."
    print(json.dumps(report, indent=2))
    sys.exit(1 if error_count else 0)


if __name__ == "__main__":
    main()
