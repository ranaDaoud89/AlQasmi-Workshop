#!/usr/bin/env python3
"""Render the dashboard page offline and screenshot it with headless Chrome.

Usage: python3 render.py PAGE.html TASKS.csv OUT.png [--height 1300] [--dark]

PAGE.html is the `text` field of the artifact's files/index.html document.
A small shim stands in for the artifact runtime (dash.calc/draw/data/params,
dash.colors, host CSS variables). d3 is downloaded next to the output once.
"""
import argparse, csv, json, os, re, subprocess, urllib.request

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
D3 = "https://cdn.jsdelivr.net/npm/d3@7/dist/d3.min.js"

LIGHT = "--color-fg:#1f2328;--color-bg:#fff;--color-fg-muted:#6a6f76;--color-border-line:#e4e4e7;--color-panel:#f6f6f7;--cds-text-secondary:#555;--cds-surface-popover:#fff;--cds-border:#ddd;--cds-shadow-popover:0 2px 8px #0002;--cds-chart-muted:#9aa;--color-ok:#2e8b57;--color-warn:#c98a00;--color-bad:#c0392b;"
DARK = "--color-fg:#ececec;--color-bg:#1b1b1d;--color-fg-muted:#a0a0a6;--color-border-line:#333;--color-panel:#242427;--cds-text-secondary:#bbb;--cds-surface-popover:#2a2a2d;--cds-border:#444;--cds-shadow-popover:0 2px 8px #0008;--cds-chart-muted:#778;--color-ok:#4cc38a;--color-warn:#e0aa30;--color-bad:#ff7a63;"
BASE = ("--cds-gap-xs:4px;--cds-gap-sm:8px;--cds-gap-md:12px;--cds-gap-lg:20px;--cds-gap-xl:32px;"
        "--cds-pad-md:12px;--cds-pad-lg:20px;--cds-pad-xl:32px;--cds-radius:8px;"
        "--cds-font-size-body:14px;--cds-font-size-caption:12px;--cds-font-size-heading:18px;--cds-font-size-title:28px;"
        "--cds-font-weight-medium:500;--font-anthropic-sans:'Segoe UI',Tahoma,Arial,sans-serif;--font-anthropic-serif:Georgia,serif")

SHIM = """
const TASKS=%s;const DEF=%s;
const calcs={},draws={},res={};let P={...DEF};
window.dash={colors:['#5B8DB8','#7FB5A0','#C9A66B','#B58BA5','#8E9AAF'],
params:()=>({...P}),setParams:o=>{Object.assign(P,o);run();},resetParams:()=>{P={...DEF};run();},
data:id=>res[id]||{status:'loading',data:[]},calc:(id,c)=>{calcs[id]=c;},draw:(n,f)=>{draws[n]=f;}};
function run(){for(const id in calcs){try{res[id]={status:'ok',data:calcs[id].fn(TASKS)};}catch(e){res[id]={status:'error',data:[]};console.error(id,e);}}
for(const n in draws)document.querySelectorAll('[data-draw="'+n+'"]').forEach(el=>draws[n](el));}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("page"); ap.add_argument("csv"); ap.add_argument("out")
    ap.add_argument("--height", type=int, default=1300)
    ap.add_argument("--width", type=int, default=1200)
    ap.add_argument("--dark", action="store_true")
    ap.add_argument("--params", default='{"owner":"","status":"","from":"","to":""}',
                    help="JSON of initial params, e.g. a filter to preview")
    a = ap.parse_args()

    out = os.path.abspath(a.out); work = os.path.dirname(out)
    d3 = os.path.join(work, "d3.min.js")
    if not os.path.exists(d3):
        urllib.request.urlretrieve(D3, d3)

    rows = list(csv.DictReader(open(a.csv, encoding="utf-8-sig")))
    page = open(a.page, encoding="utf-8").read()
    page = re.sub(r"<meta[^>]*>", "", page)
    m = re.search(r"<script>(.*)</script>", page, re.S)
    body, js = page.replace(m.group(0), ""), m.group(1)
    css = ":root{%s%s}body{margin:0;padding:28px;background:var(--color-bg)}" % (DARK if a.dark else LIGHT, BASE)
    shim = SHIM % (json.dumps(rows, ensure_ascii=False), a.params)
    html = ("<!doctype html><html lang=ar><meta charset=utf-8><style>%s</style>"
            "<script src=d3.min.js></script><body>%s<script>%s\n%s\nrun();</script></body></html>") % (css, body, shim, js)
    tmp = out[:-4] + ".render.html"
    open(tmp, "w", encoding="utf-8").write(html)
    flags = ["--headless=new", "--disable-gpu", "--hide-scrollbars",
             f"--window-size={a.width},{a.height}", "--virtual-time-budget=4000",
             f"--screenshot={out}"]
    if a.dark:
        flags.append("--force-dark-mode")
    subprocess.run([CHROME, *flags, "file://" + tmp], capture_output=True)
    print(out if os.path.exists(out) else "screenshot failed")


if __name__ == "__main__":
    main()
