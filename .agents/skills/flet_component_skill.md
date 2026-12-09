# Skill — Flet Components (Grid, Charts, RTL)

## Component structure
- One file per component in `src/ui/components/`; class exposes `build()`/control and `update_state(...)`; no business logic.
- State flows from `ui/state/app_state.py` (observable); components subscribe, never mutate core objects directly.
- All text via translator `t("key")`; colors from `ui/theme.py` tokens.

## Spreadsheet grid
- Fixed first column (item), scrollable period columns, sticky total row.
- Cell parsing: normalise Persian/Arabic digits and `,`/`،` before `float()`.
- TSV paste via dialog (browser clipboard permissions are unreliable); copy via `page.set_clipboard`.
- Row tools (fill right, growth %, interpolate, scale, clear) are pure functions in `ui/state` or `core`, unit-tested without Flet.
- Every edit goes through `UndoManager` (snapshot/command).

## Charts
- Prefer Flet native charts for line/bar/pie; use pure-Python SVG (`core/export/svg_charts.py`) for spider/heatmap/BEP so the same SVG feeds the HTML report.
- Persian labels: Vazirmatn font, RTL text direction, mirrored axes only where semantically correct.

## RTL checklist
- Toggle `page.rtl`; verify tree, tables, dialogs, snackbars mirror.
- Use `ft.Alignment`/start-end semantics instead of left/right.
- Test both languages visually before finishing a UI phase.
