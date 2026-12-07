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
--show prints the evaluated value of the given cells. SPARKLINE cells are skipped: only Google Sheets
evaluates them.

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


def is_error(res):
    return res is None or (isinstance(res, str) and (res.startswith("#") or res.startswith("EXC")))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path")
    ap.add_argument("--order", nargs=3, metavar=("LOW", "MID", "HIGH"))
    ap.add_argument("--forbid", nargs="+", default=[])
    ap.add_argument("--placeholders", action="store_true")
    ap.add_argument("--notes", action="store_true")
    ap.add_argument("--show", nargs="+", default=[])
    args = ap.parse_args()

    wb = openpyxl.load_workbook(args.path)  # formulas, no cached values
    fd, clean = tempfile.mkstemp(suffix=".xlsx")
    os.close(fd)
    try:
        wb.save(clean)  # the saved copy carries no cached results, so pycel must compute everything
        sys.modules.setdefault("check_formulas", sys.modules[__name__])
        xl = ExcelCompiler(filename=clean, plugins=["check_formulas"])
        failures = total = errors = 0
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
                    if not (isinstance(v, str) and v.startswith("=")) or "SPARKLINE" in v.upper():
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
        print(f"formulas {total} errors {errors}")
        failures += scan_parts(args.path, forbid, args.placeholders, cell_hits)
        failures += errors
        if args.order:
            vals = [xl.evaluate(ref) for ref in args.order]
            ok = all(isinstance(x, (int, float)) for x in vals) and vals[0] <= vals[1] <= vals[2]
            print(f"order {'OK' if ok else 'FAIL'}: " + " <= ".join(f"{r}={x}" for r, x in zip(args.order, vals)))
            failures += 0 if ok else 1
        for ref in args.show:
            print(ref, xl.evaluate(ref))
    finally:
        os.unlink(clean)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
