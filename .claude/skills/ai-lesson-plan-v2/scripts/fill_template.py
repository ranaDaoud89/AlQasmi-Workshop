#!/usr/bin/env python3
"""Fill the official Arabic AI-lesson-plan template (assets/template.docx) from a JSON file.

Usage:
    python3 fill_template.py plan.json output.docx [--template path/to/template.docx]

Needs python-docx (pip3 install python-docx). The original template is edited in
place (not rebuilt), so its header, fonts, borders and RTL layout are preserved.
See SKILL.md for the JSON keys.
"""
import argparse
import copy
import json
import re
import sys
from pathlib import Path

try:
    import docx
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
except ImportError:
    sys.exit("python-docx is missing. Run: python3 -m pip install python-docx  (Windows: py -m pip install python-docx)")

# Windows consoles default to a legacy code page that cannot print Arabic paths.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

DEFAULT_TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "template.docx"

# Keys that map to a single value cell in table 0 (row index -> json key).
SIMPLE_ROWS = {
    0: "designer", 1: "domain", 2: "curriculum_topic", 3: "lesson_topic",
    4: "grade", 5: "duration", 6: "summary", 7: "objectives", 8: "terms",
    9: "prior_knowledge", 10: "computing_value", 16: "ai_purpose",
    20: "sources", 21: "differentiation", 22: "outcome", 23: "transparency",
}
FLOW_ROWS = {"opening": 1, "main": 2, "summary": 3, "homework": 4,
             "assessment": 5, "enrichment": 6}
CHECKED, UNCHECKED = "☒", "☐"  # ☒ ☐


def as_lines(value):
    """Accept a string or a list; lists become '• ' bullet lines."""
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return ["• " + str(v).strip() for v in value if str(v).strip()]
    return [l for l in str(value).split("\n")]


FONT, SIZE = "Traditional Arabic", "28"  # the template's own body font, 14pt


def _normalize_run(rpr):
    """Empty template cells carry no formatting and would fall back to Calibri 11;
    give every filled run the template's body font so all cells look alike."""
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.insert(0, fonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs"):
        fonts.set(qn(attr), FONT)
    for tag in ("w:sz", "w:szCs"):
        el = rpr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            rpr.append(el)
        el.set(qn("w:val"), SIZE)


def _rtl(p, normalize=True):
    ppr = p._p.get_or_add_pPr()
    if ppr.find(qn("w:bidi")) is None:
        ppr.insert(0, OxmlElement("w:bidi"))
    for r in p.runs:
        rpr = r._r.get_or_add_rPr()
        if rpr.find(qn("w:rtl")) is None:
            rpr.append(OxmlElement("w:rtl"))
        if normalize:
            _normalize_run(rpr)


def set_paragraph_text(p, text):
    """Replace a paragraph's text, keeping the formatting of its first run."""
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
    else:
        p.add_run(text)
    _rtl(p)


def set_cell(cell, lines):
    """Replace all content of a cell with the given lines (one paragraph each)."""
    lines = lines or [""]
    first, rest = cell.paragraphs[0], cell.paragraphs[1:]
    for p in rest:
        p._p.getparent().remove(p._p)
    set_paragraph_text(first, lines[0])
    prev = first
    for line in lines[1:]:
        new = copy.deepcopy(first._p)
        prev._p.addnext(new)
        prev = docx.text.paragraph.Paragraph(new, first._parent)
        set_paragraph_text(prev, line)


def fill_after_label(p, value, normalize=True):
    """'label: ______' -> 'label: value' keeping label formatting."""
    value = " ".join(as_lines(value)) if value else ""
    for r in p.runs:
        r.text = re.sub(r"_+", "", r.text)
    if not value:
        return
    last = p.runs[-1]
    new = copy.deepcopy(last._r)
    last._r.addnext(new)
    run = docx.text.run.Run(new, p)
    run.text = " " + value
    run.bold = False
    for tag in ("w:highlight", "w:shd"):  # keep the label's marking off the answer
        el = new.rPr.find(qn(tag)) if new.rPr is not None else None
        if el is not None:
            new.rPr.remove(el)
    _rtl(p, normalize)


def insert_after(p, text):
    new = copy.deepcopy(p._p)
    p._p.addnext(new)
    np_ = docx.text.paragraph.Paragraph(new, p._parent)
    set_paragraph_text(np_, text)
    for r in np_.runs:
        r.bold = False
    return np_


def fill_axis(row, items, application, label_prefix):
    cell = row.cells[2]
    paras = cell.paragraphs
    option_paras = [p for p in paras if p.text.strip().startswith(UNCHECKED)]
    app_para = paras[-1]
    wanted = set(items)
    for i, p in enumerate(option_paras, 1):
        if i in wanted:
            p.runs[0].text = p.runs[0].text.replace(UNCHECKED, CHECKED)
        else:
            p._p.getparent().remove(p._p)  # template says: delete what does not fit
    fill_after_label(app_para, application, normalize=False)  # keep the template's smaller size in this cell


def remove_row(row):
    row._tr.getparent().remove(row._tr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan_json")
    ap.add_argument("output")
    ap.add_argument("--template", default=str(DEFAULT_TEMPLATE))
    a = ap.parse_args()

    plan = json.loads(Path(a.plan_json).read_text(encoding="utf-8-sig"))  # -sig: Windows editors add a BOM
    d = docx.Document(a.template)
    t0, t1 = d.tables[0], d.tables[1]

    # Header lines (course / lecturer / date)
    for idx, key in ((1, "course"), (2, "lecturer"), (3, "date")):
        if plan.get(key):
            fill_after_label(d.paragraphs[idx], plan[key], normalize=False)

    rows0 = list(t0.rows)  # snapshot: we may delete rows below

    for ridx, key in SIMPLE_ROWS.items():
        if plan.get(key):
            set_cell(rows0[ridx].cells[2], as_lines(plan[key]))

    # AI integration axis: keep only the chosen axis row.
    axis = int(plan.get("axis", 0) or 0)
    if axis in (1, 2):
        fill_axis(rows0[11 + axis], plan.get("axis_items", []),
                  plan.get("axis_application", ""), "")
        remove_row(rows0[13 if axis == 1 else 12])

    # Digital environment
    c = rows0[14].cells[2]
    fill_after_label(c.paragraphs[0], plan.get("devices"))
    approval = plan.get("teacher_approval")
    if approval is not None:
        p = c.paragraphs[1]
        txt = p.text
        yes, no = (CHECKED, UNCHECKED) if approval else (UNCHECKED, CHECKED)
        txt = re.sub(r"☐\s*نعم", f"{yes} نعم", txt)
        txt = re.sub(r"☐\s*لا", f"{no} لا", txt)
        set_paragraph_text(p, txt)

    # Tools
    c = rows0[15].cells[2]
    fill_after_label(c.paragraphs[0], plan.get("ai_tools"))
    fill_after_label(c.paragraphs[1], plan.get("tool_role"))

    # Roles
    c = rows0[17].cells[2]
    fill_after_label(c.paragraphs[0], plan.get("teacher_role"))
    fill_after_label(c.paragraphs[1], plan.get("student_role"))

    # Pedagogic value: keep the two questions, add answers under each.
    c = rows0[18].cells[2]
    q1, q2 = c.paragraphs[0], c.paragraphs[1]
    for q, key in ((q2, "verification"), (q1, "ai_added_value")):
        prev = q
        for line in as_lines(plan.get(key)):
            prev = insert_after(prev, line)

    # Ethics: keep the hint line, add the answer.
    c = rows0[19].cells[2]
    prev = c.paragraphs[-1]
    for line in as_lines(plan.get("ethics")):
        prev = insert_after(prev, line)

    # Lesson flow table
    flow = plan.get("flow", {})
    for key, ridx in FLOW_ROWS.items():
        item = flow.get(key)
        if not item:
            continue
        row = t1.rows[ridx]
        set_cell(row.cells[2], as_lines(item.get("text")))
        if item.get("time"):
            set_cell(row.cells[3], [str(item["time"])])
            for r in row.cells[3].paragraphs[0].runs:  # template has a stray blue run here
                col = r._r.rPr.find(qn("w:color")) if r._r.rPr is not None else None
                if col is not None:
                    r._r.rPr.remove(col)

    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    d.save(a.output)
    print("saved", a.output)


if __name__ == "__main__":
    main()
