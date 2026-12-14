#!/usr/bin/env python3
"""Print a Word (.docx) lesson plan as plain text for review. Standard library only.

Usage:  python3 read_plan.py plan.docx      (Windows: py read_plan.py plan.docx)
Table cells are separated by lines; each row starts with "## ".
"""
import sys
import zipfile
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def text_of(el):
    lines = ("".join(t.text or "" for t in p.iter(W + "t")).strip() for p in el.iter(W + "p"))
    return "\n".join(l for l in lines if l)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    # Windows consoles default to a legacy code page that cannot print Arabic.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    with zipfile.ZipFile(sys.argv[1]) as z:
        body = ET.fromstring(z.read("word/document.xml")).find(W + "body")
    for el in body:
        if el.tag == W + "tbl":
            for row in el.iter(W + "tr"):
                cells = [t for t in (text_of(c) for c in row.iter(W + "tc")) if t]
                if cells:
                    print("\n## " + "\n".join(cells))
        elif text_of(el):
            print(text_of(el))


if __name__ == "__main__":
    main()
