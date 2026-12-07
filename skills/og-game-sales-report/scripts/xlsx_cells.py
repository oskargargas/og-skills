#!/usr/bin/env python3
"""Read and write cells of an .xlsx without losing its native charts.

openpyxl drops charts, chart subtitles and some formatting when it saves a workbook exported from
Google Sheets. This tool edits the sheet XML in place, so charts, styles and drawings survive.

Usage:
  xlsx_cells.py dump BOOK.xlsx [SHEET ...]          print "Sheet!A1<TAB>value or =formula" for non-empty cells
  xlsx_cells.py set BOOK.xlsx EDITS.json [-o OUT]    apply cell edits (in place unless -o)
  xlsx_cells.py charts BOOK.xlsx                     list charts: file, sheet, anchor, titles, axis limits, ranges
  xlsx_cells.py chart-set BOOK.xlsx CHARTS.json [-o OUT]   change chart titles and axis limits
  xlsx_cells.py rename BOOK.xlsx OLD NEW [-o OUT]    rename a tab (refused while formulas or charts name it)
  xlsx_cells.py merge BOOK.xlsx SHEET [--unmerge RANGE ...] [--merge RANGE ...] [-o OUT]

EDITS.json: {"Sheet name": {"A1": value, ...}, ...}; value is a number, true/false, a string
(a string starting with "=" is a formula), null (clear the value, keep the cell style), or
{"text": "=literal"} for text that starts with "=" (avoid it: openpyxl and Excel read such text as a
formula). The cell keeps its style; {"value": v, "style": "B6"}
copies the style of another cell on the same sheet (read before this run's edits), and
{"value": v, "numFmt": "0\" tys. kopii\""} keeps the cell's style but changes its number format.
A replaced cell loses its hyperlink.

Every save drops all cached formula results (the workbook is marked for full recalculation; Google
Sheets recalculates on import) and removes shared strings no cell uses, so replaced text leaves the file.

CHARTS.json: {"chart4": {"title": "new title", "axis": {"l": {"min": 0, "max": null}},
"ranges": {"Diagramy!$A$124:$A$128": "Diagramy!$A$125:$A$128"}, "axis_titles": {"l": "Kopie"},
"delete_series": ["Diagramy!$E$6"]}}; "delete_series" removes the series whose name reference (c:tx) or
values reference matches; "axis_titles" edits existing axis titles; "ranges" replaces data references
exactly as `charts` prints them (cached chart values are dropped). The axis key is
the axis position (l, r, b, t); null removes a limit (automatic scaling). A new title also replaces the
chart's alt text. chart-set cannot add a title to an untitled chart or change axis titles.

Needs lxml. Run with `python3 -I`.
"""
import argparse
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

try:
    from lxml import etree
    from openpyxl.formula.translate import Translator
except ImportError as exc:  # pragma: no cover
    sys.exit(f"missing dependency ({exc.name}); install with: .venv/bin/pip install lxml openpyxl")

NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "xdr": "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing",
}
M = "{%s}" % NS["m"]


def col_index(ref):
    letters = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


def split_ref(ref):
    m = re.fullmatch(r"([A-Z]+)(\d+)", ref.upper())
    if not m:
        raise ValueError(f"bad cell reference {ref!r}")
    return m.group(1), int(m.group(2))


class Book:
    def __init__(self, path):
        self.path = Path(path)
        with zipfile.ZipFile(self.path) as z:
            self.files = {n: z.read(n) for n in z.namelist()}
        self.xml = {}
        wb = self.tree("xl/workbook.xml")
        rels = self.tree("xl/_rels/workbook.xml.rels")
        target = {r.get("Id"): r.get("Target") for r in rels.findall("rel:Relationship", NS)}
        self.sheets = {}
        for s in wb.find("m:sheets", NS):
            t = target[s.get("{%s}id" % NS["r"])].lstrip("/")
            self.sheets[s.get("name")] = t if t.startswith("xl/") else "xl/" + t
        self.original_style = {}
        for sheet, part in self.sheets.items():
            self.unshare(sheet)
            for c in self.tree(part).iter(M + "c"):
                if c.get("s"):
                    self.original_style[(sheet, c.get("r"))] = c.get("s")
        self.shared = []
        if "xl/sharedStrings.xml" in self.files:
            for si in self.tree("xl/sharedStrings.xml").findall("m:si", NS):
                self.shared.append("".join(si.itertext()))

    def tree(self, name):
        if name not in self.xml:
            self.xml[name] = etree.fromstring(self.files[name])
        return self.xml[name]

    def save(self, out):
        self.strip_caches()
        self.prune_shared()
        self.mark_recalc()
        for name, root in self.xml.items():
            self.files[name] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx", dir=Path(out).parent)
        tmp.close()
        with zipfile.ZipFile(tmp.name, "w", zipfile.ZIP_DEFLATED) as z:
            order = ["[Content_Types].xml"] + [n for n in self.files if n != "[Content_Types].xml"]
            for n in order:
                z.writestr(n, self.files[n])
        shutil.move(tmp.name, out)

    def strip_caches(self):
        """Drop every cached formula result, so no reader sees a value from before the edit."""
        for part in self.sheets.values():
            for c in self.tree(part).iter(M + "c"):
                if c.find("m:f", NS) is None:
                    continue
                v = c.find("m:v", NS)
                if v is not None:
                    c.remove(v)
                if c.get("t") in ("str", "e", "b", "n"):
                    c.attrib.pop("t", None)

    def prune_shared(self):
        """Rebuild sharedStrings.xml from the strings cells still use, so replaced text leaves the file."""
        name = "xl/sharedStrings.xml"
        if name not in self.files:
            return
        sst = self.tree(name)
        items = sst.findall("m:si", NS)
        refs = []
        for part in self.sheets.values():
            for c in self.tree(part).iter(M + "c"):
                if c.get("t") == "s":
                    v = c.find("m:v", NS)
                    if v is not None and v.text is not None:
                        refs.append(v)
        used = sorted({int(v.text) for v in refs})
        remap = {old: new for new, old in enumerate(used)}
        for v in refs:
            v.text = str(remap[int(v.text)])
        for i, si in enumerate(items):
            if i not in remap:
                sst.remove(si)
        sst.set("count", str(len(refs)))
        sst.set("uniqueCount", str(len(used)))
        self.shared = [self.shared[i] for i in used]

    def unshare(self, sheet):
        """Turn shared formulas into ordinary ones, so editing one cell cannot break its neighbours."""
        root = self.tree(self.sheets[sheet])
        masters = {}
        members = []
        for c in root.iter(M + "c"):
            f = c.find("m:f", NS)
            if f is None or f.get("t") != "shared":
                continue
            if f.text:
                masters[f.get("si")] = (c.get("r"), f.text)
            members.append((c, f))
        for c, f in members:
            if not f.text:
                origin, text = masters[f.get("si")]
                f.text = Translator("=" + text, origin=origin).translate_formula(c.get("r"))[1:]
            for attr in ("t", "si", "ref"):
                f.attrib.pop(attr, None)

    # ---- cells -------------------------------------------------------------
    def cell_value(self, c):
        f = c.find("m:f", NS)
        if f is not None and f.text:
            return "=" + f.text
        t = c.get("t")
        if t == "inlineStr":
            return "".join(c.find("m:is", NS).itertext())
        v = c.find("m:v", NS)
        if v is None or v.text is None:
            return None
        if t == "s":
            return self.shared[int(v.text)]
        if t == "b":
            return v.text == "1"
        if t in ("str", "e"):
            return v.text
        num = float(v.text)
        return int(num) if num.is_integer() else num

    def cells(self, sheet):
        root = self.tree(self.sheets[sheet])
        for c in root.iter(M + "c"):
            val = self.cell_value(c)
            if val not in (None, ""):
                yield c.get("r"), val

    def find_cell(self, sheet, ref, create=True):
        root = self.tree(self.sheets[sheet])
        data = root.find("m:sheetData", NS)
        col, rown = split_ref(ref)
        ref = f"{col}{rown}"
        row = None
        for r in data.findall("m:row", NS):
            n = int(r.get("r"))
            if n == rown:
                row = r
                break
            if n > rown:
                if not create:
                    return None
                row = etree.Element(M + "row", r=str(rown))
                r.addprevious(row)
                break
        if row is None:
            if not create:
                return None
            row = etree.SubElement(data, M + "row", r=str(rown))
        for c in row.findall("m:c", NS):
            if c.get("r") == ref:
                return c
            if col_index(c.get("r")) > col_index(ref):
                if not create:
                    return None
                new = etree.Element(M + "c", r=ref)
                c.addprevious(new)
                return new
        if not create:
            return None
        return etree.SubElement(row, M + "c", r=ref)

    def set_cell(self, sheet, ref, value):
        style = numfmt = None
        if isinstance(value, dict) and "value" in value:
            style = value.get("style")
            numfmt = value.get("numFmt")
            value = value["value"]
        c = self.find_cell(sheet, ref)
        links = self.tree(self.sheets[sheet]).find("m:hyperlinks", NS)
        if links is not None:  # a replaced value must not keep the old link target
            for h in links.findall("m:hyperlink", NS):
                if h.get("ref") == c.get("r"):
                    links.remove(h)
            if len(links) == 0:
                links.getparent().remove(links)
        for child in list(c):
            c.remove(child)
        c.attrib.pop("t", None)
        if style:
            src_s = self.original_style.get((sheet, style.upper()))
            if src_s is None:
                src = self.find_cell(sheet, style, create=False)
                src_s = src.get("s") if src is not None else None
            if src_s:
                c.set("s", src_s)
        if numfmt:
            c.set("s", str(self.style_with_numfmt(int(c.get("s") or 0), numfmt)))
        if value is None:
            return
        if isinstance(value, dict) and "text" in value:
            value, literal = value["text"], True
        else:
            literal = False
        if isinstance(value, bool):
            c.set("t", "b")
            etree.SubElement(c, M + "v").text = "1" if value else "0"
        elif isinstance(value, (int, float)):
            etree.SubElement(c, M + "v").text = repr(value) if isinstance(value, float) else str(value)
        elif isinstance(value, str) and value.startswith("=") and not literal:
            etree.SubElement(c, M + "f").text = value[1:]
        elif isinstance(value, str):
            c.set("t", "inlineStr")
            is_ = etree.SubElement(c, M + "is")
            t = etree.SubElement(is_, M + "t")
            t.text = value
            if value != value.strip() or "\n" in value:
                t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        else:
            raise ValueError(f"{sheet}!{ref}: unsupported value {value!r}")

    def style_with_numfmt(self, xf_index, code):
        """Clone cell style xf_index with number format `code`; return the new style index."""
        st = self.tree("xl/styles.xml")
        fmts = st.find("m:numFmts", NS)
        if fmts is None:
            fmts = etree.Element(M + "numFmts", count="0")
            st.insert(0, fmts)
        fid = None
        for f in fmts.findall("m:numFmt", NS):
            if f.get("formatCode") == code:
                fid = int(f.get("numFmtId"))
        if fid is None:
            fid = max([163] + [int(f.get("numFmtId")) for f in fmts.findall("m:numFmt", NS)]) + 1
            etree.SubElement(fmts, M + "numFmt", numFmtId=str(fid), formatCode=code)
            fmts.set("count", str(len(fmts)))
        xfs = st.find("m:cellXfs", NS)
        new = etree.fromstring(etree.tostring(xfs.findall("m:xf", NS)[xf_index]))
        new.set("numFmtId", str(fid))
        new.set("applyNumberFormat", "1")
        xfs.append(new)
        xfs.set("count", str(len(xfs.findall("m:xf", NS))))
        return len(xfs.findall("m:xf", NS)) - 1

    def mark_recalc(self):
        wb = self.tree("xl/workbook.xml")
        calc = wb.find("m:calcPr", NS)
        if calc is None:
            calc = etree.SubElement(wb, M + "calcPr")
            # calcPr must follow sheets/definedNames; move it after the last of those
            anchor = wb.find("m:definedNames", NS)
            if anchor is None:
                anchor = wb.find("m:sheets", NS)
            anchor.addnext(calc)
        calc.set("fullCalcOnLoad", "1")

    # ---- charts ------------------------------------------------------------
    def chart_places(self):
        """Map chart part name -> (sheet, anchor cell)."""
        places = {}
        self.anchor_of = {}
        for sheet, part in self.sheets.items():
            relp = part.replace("worksheets/", "worksheets/_rels/") + ".rels"
            if relp not in self.files:
                continue
            for r in self.tree(relp).findall("rel:Relationship", NS):
                if not r.get("Type").endswith("/drawing"):
                    continue
                drawing = "xl/" + r.get("Target").replace("../", "")
                drels = drawing.replace("drawings/", "drawings/_rels/") + ".rels"
                if drels not in self.files:
                    continue
                target = {x.get("Id"): "xl/" + x.get("Target").replace("../", "")
                          for x in self.tree(drels).findall("rel:Relationship", NS)}
                droot = self.tree(drawing)
                for anchor in droot:
                    frm = anchor.find("xdr:from", NS)
                    chart = anchor.find(".//c:chart", NS)
                    if chart is None:
                        continue
                    cell = None
                    if frm is not None:
                        col = int(frm.find("xdr:col", NS).text)
                        row = int(frm.find("xdr:row", NS).text) + 1
                        letters = ""
                        col += 1
                        while col:
                            col, rem = divmod(col - 1, 26)
                            letters = chr(65 + rem) + letters
                        cell = f"{letters}{row}"
                    part_name = target[chart.get("{%s}id" % NS["r"])]
                    places[part_name] = (sheet, cell)
                    self.anchor_of[part_name] = anchor
        return places

    def charts(self):
        places = self.chart_places()
        for name in sorted((n for n in self.files if re.fullmatch(r"xl/charts/chart\d+\.xml", n)),
                           key=lambda n: int(re.search(r"(\d+)", n.rsplit("/", 1)[1]).group(1))):
            root = self.tree(name)
            title = root.find("c:chart/c:title", NS)
            axes = {}
            for ax in root.iter("{%s}valAx" % NS["c"], "{%s}dateAx" % NS["c"], "{%s}catAx" % NS["c"]):
                pos = ax.find("c:axPos", NS).get("val")
                sc = ax.find("c:scaling", NS)
                lim = {k: float(sc.find(f"c:{k}", NS).get("val")) for k in ("min", "max") if sc.find(f"c:{k}", NS) is not None}
                axes[pos] = lim
            yield {
                "chart": name.rsplit("/", 1)[1][:-4],
                "sheet": places.get(name, (None, None))[0],
                "anchor": places.get(name, (None, None))[1],
                "title": "".join(title.itertext()) if title is not None else None,
                "types": sorted({el.tag.split("}")[1] for el in root.find("c:chart/c:plotArea", NS) if el.tag.endswith("Chart")}),
                "axis_titles": ["".join(t.itertext()) for t in root.iter("{%s}title" % NS["c"]) if t is not title],
                "axis_limits": axes,
                "ranges": sorted({f.text for f in root.iter("{%s}f" % NS["c"])}),
            }

    def chart_set(self, chart, spec):
        root = self.tree(f"xl/charts/{chart}.xml")
        if "title" in spec:
            title = root.find("c:chart/c:title", NS)
            if title is None:
                raise ValueError(f"{chart} has no title element to edit")
            runs = title.findall(".//a:t", NS)
            if not runs:
                raise ValueError(f"{chart} title has no text runs")
            runs[0].text = spec["title"] or ""
            for t in runs[1:]:
                t.text = ""
            # the drawing's alt text repeats the title; keep it in step
            self.chart_places()
            anchor = self.anchor_of.get(f"xl/charts/{chart}.xml")
            if anchor is not None:
                for pr in anchor.iter("{%s}cNvPr" % NS["xdr"]):
                    for attr in ("descr", "title"):
                        if pr.get(attr):
                            pr.set(attr, spec["title"] or "")
        for ref in spec.get("delete_series") or []:
            sers = [ser for ser in root.iter("{%s}ser" % NS["c"])
                    if any(f.text == ref for f in ser.iter("{%s}f" % NS["c"]))]
            if not sers:
                raise ValueError(f"{chart} has no series referencing {ref!r}")
            for ser in sers:
                ser.getparent().remove(ser)
        for pos, text in (spec.get("axis_titles") or {}).items():
            ax = [a for a in root.iter("{%s}valAx" % NS["c"], "{%s}dateAx" % NS["c"], "{%s}catAx" % NS["c"])
                  if a.find("c:axPos", NS).get("val") == pos]
            runs = ax[0].findall("c:title//a:t", NS) if ax else []
            if not runs:
                raise ValueError(f"{chart} has no axis title at {pos} to edit")
            runs[0].text = text
            for t in runs[1:]:
                t.text = ""
        for old, new in (spec.get("ranges") or {}).items():
            hits = [f for f in root.iter("{%s}f" % NS["c"]) if f.text == old]
            if not hits:
                raise ValueError(f"{chart} has no data reference {old!r}")
            for f in hits:
                f.text = new
                cache = f.getnext()
                if cache is not None and cache.tag in ("{%s}numCache" % NS["c"], "{%s}strCache" % NS["c"]):
                    f.getparent().remove(cache)
        for pos, lim in (spec.get("axis") or {}).items():
            hit = [ax for ax in root.iter("{%s}valAx" % NS["c"], "{%s}dateAx" % NS["c"], "{%s}catAx" % NS["c"])
                   if ax.find("c:axPos", NS).get("val") == pos]
            if not hit:
                raise ValueError(f"{chart} has no axis at position {pos}")
            sc = hit[0].find("c:scaling", NS)
            for key in ("max", "min"):  # schema order: orientation, max, min
                if key not in lim:
                    continue
                old = sc.find(f"c:{key}", NS)
                if old is not None:
                    sc.remove(old)
                if lim[key] is not None:
                    el = etree.Element("{%s}%s" % (NS["c"], key), val=str(float(lim[key])))
                    orient = sc.find("c:orientation", NS)
                    if key == "max":
                        orient.addnext(el)
                    else:
                        (sc.find("c:max", NS) if sc.find("c:max", NS) is not None else orient).addnext(el)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dump"); d.add_argument("book"); d.add_argument("sheets", nargs="*")
    s = sub.add_parser("set"); s.add_argument("book"); s.add_argument("edits"); s.add_argument("-o", "--out")
    c = sub.add_parser("charts"); c.add_argument("book")
    rn = sub.add_parser("rename"); rn.add_argument("book"); rn.add_argument("old"); rn.add_argument("new"); rn.add_argument("-o", "--out")
    mg = sub.add_parser("merge"); mg.add_argument("book"); mg.add_argument("sheet")
    mg.add_argument("--unmerge", nargs="+", default=[]); mg.add_argument("--merge", nargs="+", default=[]); mg.add_argument("-o", "--out")
    cs = sub.add_parser("chart-set"); cs.add_argument("book"); cs.add_argument("spec"); cs.add_argument("-o", "--out")
    args = ap.parse_args()
    book = Book(args.book)
    if args.cmd == "dump":
        for sheet in args.sheets or list(book.sheets):
            if sheet not in book.sheets:
                sys.exit(f"no sheet {sheet!r}; sheets: {', '.join(book.sheets)}")
            for ref, val in book.cells(sheet):
                print(f"{sheet}!{ref}\t{str(val).replace(chr(10), ' / ')}")
    elif args.cmd == "charts":
        for ch in book.charts():
            print(json.dumps(ch, ensure_ascii=False))
    elif args.cmd == "set":
        edits = json.loads(Path(args.edits).read_text(encoding="utf-8"))
        n = 0
        for sheet, cells in edits.items():
            if sheet not in book.sheets:
                sys.exit(f"no sheet {sheet!r}; sheets: {', '.join(book.sheets)}")
            for ref, val in cells.items():
                book.set_cell(sheet, ref, val)
                n += 1
        book.save(args.out or args.book)
        print(f"set {n} cells -> {args.out or args.book}")
    elif args.cmd == "rename":
        if args.old not in book.sheets:
            sys.exit(f"no sheet {args.old!r}")
        if args.new in book.sheets or len(args.new) > 31 or re.search(r"[\\/:*?\[\]]", args.new) \
                or args.new.startswith("'") or args.new.endswith("'") or not args.new.strip():
            sys.exit(f"invalid or duplicate tab name {args.new!r} (unique, 1-31 characters, none of \\ / : * ? [ ])")
        dn = book.tree("xl/workbook.xml").find("m:definedNames", NS)
        if dn is not None and any(args.old in (d.text or "") for d in dn):
            sys.exit(f"{args.old!r} is used in defined names; rename it in Google Sheets instead")
        needles = (f"'{args.old}'!", f"{args.old}!")
        users = [f"{s}!{r}" for s in book.sheets for r, v in book.cells(s)
                 if isinstance(v, str) and v.startswith("=") and any(n in v for n in needles)]
        users += [ch["chart"] for ch in book.charts() if any(n in rg for rg in ch["ranges"] for n in needles)]
        if users:
            sys.exit(f"{args.old!r} is referenced by: {', '.join(users[:20])}")
        for s_ in book.tree("xl/workbook.xml").find("m:sheets", NS):
            if s_.get("name") == args.old:
                s_.set("name", args.new)
        book.save(args.out or args.book)
        print(f"renamed {args.old!r} -> {args.new!r}")
    elif args.cmd == "merge":
        root = book.tree(book.sheets[args.sheet])
        mc = root.find("m:mergeCells", NS)
        if mc is None:
            mc = etree.Element(M + "mergeCells")
            root.find("m:sheetData", NS).addnext(mc)
        have = {m.get("ref"): m for m in mc.findall("m:mergeCell", NS)}
        for ref in args.unmerge:
            if ref not in have:
                sys.exit(f"{args.sheet} has no merged range {ref}")
            mc.remove(have.pop(ref))
        for ref in args.merge:
            if ref in have:
                continue
            etree.SubElement(mc, M + "mergeCell", ref=ref)
        mc.set("count", str(len(mc)))
        book.save(args.out or args.book)
        print(f"merged {len(args.merge)}, unmerged {len(args.unmerge)} -> {args.out or args.book}")
    elif args.cmd == "chart-set":
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
        for chart, cs_ in spec.items():
            book.chart_set(chart, cs_)
        book.save(args.out or args.book)
        print(f"changed {len(spec)} charts -> {args.out or args.book}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
