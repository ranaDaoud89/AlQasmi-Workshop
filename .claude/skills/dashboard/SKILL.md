---
name: dashboard
description: لوحة معلومات — use when changing, extending, checking or screenshotting the Task Manager dashboard (لوحة معلومات مدير المهام) of this project, the Claude Artifact built from tasks.csv. Triggers on requests like "أضف زر/مرشح/رسم للوحة"، "غيّر تصميم اللوحة"، "صوّر اللوحة"، or any edit to its cards, charts, overdue table, filters, export or print.
---

# لوحة معلومات (Task Manager dashboard)

This skill lives in the project repo. Run commands from the repo root (sample data `tasks.csv`, `screenshots/`). The dashboard is a Claude Artifact of the Data/dashboard type, not a local file:

- slug `dc209d14-b0f6-4d76-a21a-e3256a86ab12`
- link https://claude.ai/artifact/UBa9x9C4yjMSuD2Yvhrg1F

Answer the user in Arabic, and end with the link and what was not verified.

## Access

The artifact belongs to its owner and starts private. A teammate can read or edit it only after the owner shares it from the artifact page on claude.ai. If a `db_get` returns `exists: false` or a write is refused, say that the dashboard has not been shared with this user; do not create a new artifact instead.

## Documents

| Path | Holds |
|---|---|
| `files/index.html` | The whole page in field `text`: CSS, HTML, one `<script>` |
| `dash/params` | Filter defaults: `owner`, `status`, `from`, `to` (all `""`) |
| `datasets/tasks` | CSV file source (`fixed:true`, uploaded copy of `tasks.csv` without BOM) |
| `dash/meta` | Title, `lang:"ar"` |

## Workflow

1. **Read first.** `db_get` on `files/index.html` (and `dash/params` if filters change). Edit only what the request needs.
2. **Edit in place** with `db_str_replace` (field `text`), one unique `old_str` per change. Useful anchors:
   - CSS: insert new rules before `.tm-clear{font:inherit;`
   - Script: insert new draws before `dash.draw('pie',el=>`
   - Filter bar: `<span class='tm-range' data-draw='presets'></span>`
3. **New param?** Add it to `dash/params` with `db_write` (`set`, with the document's `ifVersion`) before the page uses it, and add it to every calc it should affect.
4. **Data change?** Edit `tasks.csv`, upload a BOM-stripped copy with `upload_asset`, then point `datasets/tasks.source.url` at the new blob. Keep the title prefix "Sample —" because the data is invented.
5. **Verify offline** (below), then tell the user what changed and that the live page was not opened.

## Page rules (artifact runtime)

- Keep `<meta name='dash-one-writer'>` first. Scripts write only inside `data-draw` elements via `dash.draw(name, fn)`; a draw rebuilds its element on every param change.
- Static controls get `addEventListener`; never `on…=` attributes, `<script src>` or `<link>`.
- Every number comes from `dash.calc(id, {title, description, inputs:['tasks'], fn})` and is read with `dash.data(id)` (`status` is loading/ok/error). Mark shown values with `data-source`, `data-field`, `data-row` or `data-where`.
- Calcs: `kpis` (one row), `by_status`, `by_owner`, `overdue`. Each filters itself; `by_status` ignores `status` and `by_owner` ignores `owner` on purpose.
- `d3` v7 is provided. Browser APIs such as downloads (CSV export) and `window.print()` may be blocked by the host; say so when adding one.

## Design system (keep it)

- RTL wrapper `<div class='tm' dir='rtl' lang='ar'>`. SVGs use `direction:ltr` and draw bars growing left from right-side labels.
- Three colors only: `--c-ink` indigo, `--c-teal` teal, `--c-alert` vermilion (overdue only). Dark-mode values are in the `prefers-color-scheme` block. Use tints of these, not new hues; encode priority by shape.
- Big numbers in `.tm-num`; the overdue card `.tm-kpi-hero` stays first and largest.
- Buttons: `.tm-export` (outlined), `.tm-preset` (pill, `aria-pressed`), `.tm-clear`. Header rows use `.tm-head`. New controls must be hidden in the `@media print` block.

## Fixed reference date

Overdue means status is not منتهية and due date is before `2026-12-05`. That date is written into the `kpis` and `overdue` calcs and the `presets` draw (weeks start Sunday). Do not switch to today's date unless the user asks: the sample is built so exactly 6 tasks are overdue.

## Verify offline

The live page cannot be screenshotted without sign-in. Render a local copy:

```bash
python3 .claude/skills/dashboard/scripts/render.py PAGE.html tasks.csv OUT.png --height 1300
```

- `PAGE.html`: the `text` field of `files/index.html`, saved to the scratchpad.
- `--params '{"owner":"سارة","status":"","from":"","to":""}'` previews a filter; `--dark` uses dark CSS variables.
- The shim fakes `dash.*`, `dash.colors` and the host CSS variables, so colors and spacing are close but not identical to the host. Read the PNG and check RTL, the overdue emphasis, and that no section shows "—" or an error.
- Keep `PAGE.html` and output in the scratchpad; put screenshots meant for the user in the project's `screenshots/` folder.
