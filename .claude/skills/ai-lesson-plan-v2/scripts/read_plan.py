#!/usr/bin/env python3
"""Print the contents of a lesson plan (.docx built on the template) as plain text for review.

Usage:  python3 read_plan.py plan.docx      (Windows: py read_plan.py plan.docx)
"""
import sys

try:
    import docx
except ImportError:
    sys.exit("python-docx is missing. Run: python3 -m pip install python-docx  (Windows: py -m pip install python-docx)")

# Windows consoles default to a legacy code page that cannot print Arabic.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")


def unique(cells):
    """Merged cells repeat in python-docx; keep each one once."""
    seen, out = [], []
    for c in cells:
        if c._tc not in seen:
            seen.append(c._tc)
            out.append(c.text.strip())
    return [t for t in out if t]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    d = docx.Document(sys.argv[1])
    for p in d.paragraphs:  # header lines, lesson-flow title and reflection section
        if p.text.strip():
            print(p.text.strip())
    for n, table in enumerate(d.tables, 1):
        print(f"\n===== table {n} =====")
        for row in table.rows:
            cells = unique(row.cells)
            if cells:
                print("\n## " + cells[0])
                for text in cells[1:]:
                    print(text)


if __name__ == "__main__":
    main()
