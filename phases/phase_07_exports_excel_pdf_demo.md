# Phase 7 — Exports & Demo Projects

**Branch:** `feat/phase-07-exports-demo` · **Commit:** `feat(export): add Excel, HTML report and demo projects`

## Prereq
Phases 5 and 6.

## Files
`src/core/export/{excel_exporter,html_pdf_reporter}.py`, `src/core/demo/*` (Industrial, Tech SaaS, Agriculture), export menu UI, web Blob download helper.

## Requirements
- `openpyxl` multi-sheet workbook (all schedules, inputs, KPIs), `rightToLeft` for Persian, number formats.
- Self-contained HTML5/CSS3 report: embedded SVG charts, `@media print` pagination, Vazirmatn, browser print-to-PDF; optional `fpdf2`.
- 3 verified demo projects loadable from the project manager.
- Downloads work in the browser (Blob) with no server.

## Tests
`test_storage_and_exports.py` export parts: workbook opens and values match, HTML contains key sections, demos balance and match expected KPIs.

## DoD
- [ ] Exports work on web; Rule 05 + web build pass; docs updated; STOP
