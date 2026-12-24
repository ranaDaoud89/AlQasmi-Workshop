# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

There is no build system, package manifest, tests or source code here. The folder holds sample data and screenshots for an Arabic "Task Manager" dashboard. The dashboard itself is **not in this folder**: it is a Claude Artifact (Data/dashboard type) published at https://claude.ai/artifact/UBa9x9C4yjMSuD2Yvhrg1F, slug `dc209d14-b0f6-4d76-a21a-e3256a86ab12`.

- `tasks.csv`: 30 invented tasks (UTF-8 with BOM). Columns: `العنوان,المسؤول,الحالة,الأولوية,تاريخ الاستحقاق`. Values: 5 owners, status جديدة/قيد التنفيذ/منتهية, priority عالية/متوسطة/منخفضة. Exactly 6 tasks are overdue against 2026-12-05.
- `.claude/skills/dashboard/`: the shared project skill for editing and screenshotting the dashboard; it holds the detailed workflow and `scripts/render.py`. Keep it and this file in sync.
- `screenshots/`: before/after renders of the dashboard design pass (local reproductions, not captures of the live page).

## Editing the dashboard

Edit it with the `mcp__claude-artifacts__*` tools, not with local files. The page lives in database documents:

- `files/index.html`: the whole page (HTML, CSS, one `<script>`). Change it with `db_str_replace` on field `text`; every edit creates a new version.
- `dash/params`: filter defaults. Any key used with `dash.setParams` must exist here (`owner`, `status`, `from`, `to`).
- `datasets/tasks`: points to an uploaded copy of the CSV (BOM stripped, `/_blob/...`). Changing `tasks.csv` locally does not update the dashboard; re-upload and update this document.
- `dash/meta`: title and `lang: "ar"`.

Rules from the artifact runtime that the page must follow:

- Starts with `<meta name='dash-one-writer'>`. Scripts may write only inside elements marked `data-draw`; use `dash.draw(name, fn)` for those. Static controls (buttons, inputs) get listeners via `addEventListener`, never `on…=` attributes. No `<script src>` or `<link>`.
- All numbers come from `dash.calc(id, {inputs:['tasks'], fn})` and are read with `dash.data(id)`. Mark rendered values with `data-source`/`data-field`/`data-row` (or `data-where`) so each figure is traceable.
- `d3` v7 is provided by the runtime. `dash.colors` and the CSS variables (`--color-fg`, `--cds-*`) are also host-provided, so they are absent when the page is opened outside the artifact.

## Design decisions to preserve

- RTL: wrapper `.tm` has `dir='rtl'`; SVG charts are forced `direction:ltr` and drawn so bars grow leftwards from labels on the right.
- Exactly three colors: indigo `--c-ink`, teal `--c-teal`, vermilion `--c-alert`. Vermilion is reserved for overdue only. Priority is shown by shape (filled, half, empty circle), not color.
- "Overdue" = not منتهية and due before the fixed date `asof='2026-12-05'`, which is embedded in the `kpis` and `overdue` calcs. It is deliberately not today's date, so the count stays at 6. The date-range presets (this week, this month, next month) use the same fixed date, and weeks start on Sunday.
- Filters cross-apply: clicking a pie slice sets `status`, a bar sets `owner`, clicking again clears; date inputs set `from`/`to` against the due date. Each calc must apply every filter that should affect it (`by_status` ignores `status`, `by_owner` ignores `owner`, so those charts keep showing their alternatives).

## Verifying changes

The page has never been checked in the published runtime (no `data/users/me/check` or `runs` document existed because nobody had it open). To look at it offline, render a copy with a small `dash` shim (calc/draw/params over the CSV rows), `d3.min.js`, and the CSS variables defined, then screenshot with headless Chrome. Keep such scratch files out of this folder.
