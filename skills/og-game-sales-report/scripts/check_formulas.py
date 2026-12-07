#!/usr/bin/env python3
"""Check an .xlsx report before it goes to Google Sheets.

Usage:
  check_formulas.py REPORT.xlsx [--order LOW MID HIGH] [--forbid TERM ...] [--placeholders] [--show CELL ...]

Checks, each failing the run (exit 1):
- every formula is re-evaluated from scratch (a copy without cached values is evaluated, so stale
  results from the file that produced the workbook cannot hide errors); all errors are listed;
- --order: the three cells (e.g. "'Szacunek'!D38" "'Szacunek'!D39" "'Szacunek'!D40") satisfy low <= mid <= high;
- --forbid: no cell, tab name, chart text, alt text or leftover shared string contains any TERM
  (case-insensitive), e.g. names from the previous report or terms the user put off-limits;
- --placeholders: no cell text or chart text still contains a bracketed template placeholder such as
  "[Gra]", "[link]" or "[…]".
- --notes: no cell contains working notes meant for agents (TODO, FIXME, brief, subagent, "operator Drive",
  "agent "); check each hit, a quoted source can use the words legitimately.
- --layout TEMPLATE.xlsx: the Executive summary keeps the template's fixed layout – tile labels, question
  headings, headline formulas, source lines (must start with „Źródło”), number formats, merged ranges and chart anchors – and the Szacunek
  budget block (rows 66–77) keeps its labels and formulas. Reports stay comparable side by side.
  Dashboard charts must keep their anchors and chart types. Texts longer than the dashboard fits
  (description I1 over 250 characters, context lines over 200) are listed as warnings.
--show prints the evaluated value of the given cells. Sheets-only formulas (SPARKLINE and anything
else Google Sheets exported as __xludf.DUMMYFUNCTION) are skipped and counted: only Google Sheets
evaluates them. Prefer Excel-compatible functions (SUMIFS, COUNTIFS, SUMPRODUCT) in chart helpers.

Needs openpyxl and pycel (tested with openpyxl 3.1.5, pycel 1.0b30): run with a venv's python and -I.
"""
import argparse
import ast
import html
import os
import re
import statistics
import sys
import tempfile
import zipfile

# pycel still calls ast.Str / ast.Num, which newer Python versions removed
if not hasattr(ast, "Str"):
    ast.Str = lambda s=None, **k: ast.Constant(value=s)
if not hasattr(ast, "Num"):
    ast.Num = lambda n=None, **k: ast.Constant(value=n)

try:
    import openpyxl
    from pycel import ExcelCompiler
except ImportError as exc:  # pragma: no cover
    sys.exit(f"missing dependency ({exc.name}); install with: python3 -m venv .venv && .venv/bin/pip install openpyxl pycel")

PLACEHOLDER = re.compile(r"\[[^\]\n]{1,200}\]")
TEXT = re.compile(r"<a:t>([^<]*)</a:t>")


def _flat(a):
    if isinstance(a, (tuple, list)):
        for x in a:
            yield from _flat(x)
    else:
        yield a


def median(*args):
    vals = [x for x in _flat(args) if isinstance(x, (int, float)) and not isinstance(x, bool)]
    return statistics.median(vals) if vals else "#NUM!"


def counta(*args):
    return sum(1 for x in _flat(args) if x not in (None, ""))


def scan_parts(path, forbid, placeholders, cell_hits):
    """Scan the raw package: charts, drawings (alt text), tab names and orphaned shared strings."""
    failures = 0
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if not name.endswith(".xml"):
                continue
            raw = z.read(name).decode("utf-8", "ignore")
            low = html.unescape(raw).lower()
            sheet_part = name.startswith("xl/worksheets/") or name == "xl/sharedStrings.xml"
            for t in forbid:
                if t in low and (not sheet_part or (name == "xl/sharedStrings.xml" and t not in cell_hits)):
                    failures += 1
                    where = "unused shared string" if sheet_part else name
                    print(f"FORBIDDEN {where} '{t}'")
            if placeholders and name.startswith("xl/charts/"):
                for txt in TEXT.findall(raw):
                    if PLACEHOLDER.search(html.unescape(txt)):
                        failures += 1
                        print(f"PLACEHOLDER {name}: {html.unescape(txt)[:90]}")
    return failures


ES = "Executive summary"
FIXED_ES = ["B7", "F7", "J7", "N7", "B8", "F8", "J8", "N8", "J10", "N10",
            "B13", "F13", "J13", "N13",
            "B20", "B21", "F21", "J21", "N21", "B22", "F22", "J22", "N22", "B23", "F23", "J23", "N23",
            "B24", "F24", "J24", "N24", "B28", "J28", "B29", "B31", "B33", "B35", "B37"]
SOURCE_ES = ["B11", "F11", "J11", "N11", "J17", "N17", "B26"]  # source lines: free text, must start with „Źródło”
FORMATS_ES = ["B8", "F8", "J8", "N8", "N10", "F14", "J14", "N14"]
FIXED_SZ = [f"{c}{r}" for r in range(66, 78) for c in "A"] + [f"B{r}" for r in range(71, 78)]


def chart_anchors(path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("xlsx_cells", os.path.join(os.path.dirname(os.path.abspath(__file__)), "xlsx_cells.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return sorted((c["sheet"], c["anchor"], tuple(c["types"])) for c in mod.Book(path).charts() if c["sheet"] == ES)


LENGTH_LIMITS = [("I1", 250)] + [(f"{c}{r}", 200) for r in (9, 10, 15, 16, 25) for c in "BFJN"]


def check_layout(report_wb, report_path, template_path):
    """Compare the report's fixed dashboard layout with the template; return the number of differences."""
    tpl = openpyxl.load_workbook(template_path)
    bad = 0
    for sheet, cells in ((ES, FIXED_ES), ("Szacunek", FIXED_SZ)):
        if sheet not in report_wb.sheetnames:
            print(f"LAYOUT missing tab {sheet}")
            bad += 1
            continue
        for ref in cells:
            want, got = tpl[sheet][ref].value, report_wb[sheet][ref].value
            if want != got:
                bad += 1
                print(f"LAYOUT {sheet}!{ref}: expected {str(want)[:70]!r}, found {str(got)[:70]!r}")
    for ref in SOURCE_ES:
        got = report_wb[ES][ref].value
        if not (isinstance(got, str) and got.startswith("Źródło")):
            bad += 1
            print(f"LAYOUT {ES}!{ref} must be the tile's source line starting with „Źródło”, found {str(got)[:70]!r}")
    for ref in FORMATS_ES:
        want, got = tpl[ES][ref].number_format, report_wb[ES][ref].number_format
        if want != got:
            bad += 1
            print(f"LAYOUT format {ES}!{ref}: expected {want!r}, found {got!r}")
    want = sorted(str(r) for r in tpl[ES].merged_cells.ranges)
    got = sorted(str(r) for r in report_wb[ES].merged_cells.ranges)
    if want != got:
        bad += 1
        print(f"LAYOUT merged ranges differ: missing {sorted(set(want) - set(got))[:8]}, extra {sorted(set(got) - set(want))[:8]}")
    want, got = chart_anchors(template_path), chart_anchors(report_path)
    trends = report_wb[ES]["F14"].value
    if isinstance(trends, str) and trends.lower().startswith("brak danych"):
        want = [c for c in want if c[1] != "F16"]  # no Trends data: the mini chart is removed, never repurposed
    if want != got:
        bad += 1
        print(f"LAYOUT dashboard charts differ (sheet, anchor, type): expected {want}, found {got}")
    for ref, limit in LENGTH_LIMITS:
        v = report_wb[ES][ref].value
        if isinstance(v, str) and not v.startswith("=") and len(v) > limit:
            print(f"WARNING {ES}!{ref} has {len(v)} characters (limit {limit}); it may be cut off in the export")
    print(f"layout differences {bad}")
    return bad


def is_error(res):
    return res is None or (isinstance(res, str) and (res.startswith("#") or res.startswith("EXC")))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path")
    ap.add_argument("--order", nargs=3, metavar=("LOW", "MID", "HIGH"))
    ap.add_argument("--forbid", nargs="+", default=[])
    ap.add_argument("--placeholders", action="store_true")
    ap.add_argument("--notes", action="store_true")
    ap.add_argument("--layout", metavar="TEMPLATE")
    ap.add_argument("--show", nargs="+", default=[])
    args = ap.parse_args()

    wb = openpyxl.load_workbook(args.path)  # formulas, no cached values
    fd, clean = tempfile.mkstemp(suffix=".xlsx")
    os.close(fd)
    try:
        wb.save(clean)  # the saved copy carries no cached results, so pycel must compute everything
        sys.modules.setdefault("check_formulas", sys.modules[__name__])
        xl = ExcelCompiler(filename=clean, plugins=["check_formulas"])
        failures = total = errors = sheets_only = 0
        forbid = [t.lower() for t in args.forbid]
        notes = ["todo", "fixme", "brief", "subagent", "operator drive", "agent "] if args.notes else []
        cell_hits = set()
        for ws in wb:
            for row in ws.iter_rows():
                for c in row:
                    v = c.value
                    if isinstance(v, str):
                        low = v.lower()
                        for t in forbid:
                            if t in low:
                                cell_hits.add(t)
                                failures += 1
                                print(f"FORBIDDEN {ws.title}!{c.coordinate} '{t}': {v[:90]}")
                        for t in notes:
                            if t in low and not v.startswith("="):
                                failures += 1
                                print(f"NOTE {ws.title}!{c.coordinate} '{t.strip()}': {v[:90]}")
                        if args.placeholders and not v.startswith("=") and PLACEHOLDER.search(v):
                            failures += 1
                            print(f"PLACEHOLDER {ws.title}!{c.coordinate}: {v[:90]}")
                    if not (isinstance(v, str) and v.startswith("=")):
                        continue
                    if "SPARKLINE" in v.upper() or "DUMMYFUNCTION" in v.upper():
                        sheets_only += 1
                        continue
                    total += 1
                    try:
                        res = xl.evaluate(f"'{ws.title}'!{c.coordinate}")
                    except Exception as exc:
                        res = f"EXC {str(exc)[-160:]}"
                    if isinstance(res, str) and not is_error(res):
                        low_res = res.lower()
                        for t in forbid:
                            if t in low_res:
                                failures += 1
                                print(f"FORBIDDEN {ws.title}!{c.coordinate} (formula result) '{t}': {res[:90]}")
                    if is_error(res):
                        errors += 1
                        print(f"ERROR {ws.title}!{c.coordinate} {v[:70]} -> {str(res)[:160]}")
        print(f"formulas {total} errors {errors} sheets-only (not evaluated) {sheets_only}")
        failures += scan_parts(args.path, forbid, args.placeholders, cell_hits)
        failures += errors
        if args.order:
            vals = [xl.evaluate(ref) for ref in args.order]
            ok = all(isinstance(x, (int, float)) for x in vals) and vals[0] <= vals[1] <= vals[2]
            print(f"order {'OK' if ok else 'FAIL'}: " + " <= ".join(f"{r}={x}" for r, x in zip(args.order, vals)))
            failures += 0 if ok else 1
        if args.layout:
            failures += check_layout(wb, args.path, args.layout)
        for ref in args.show:
            print(ref, xl.evaluate(ref))
    finally:
        os.unlink(clean)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
