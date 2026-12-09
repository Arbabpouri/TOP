# Phase 4 — Spreadsheet Grid & Input Modules

**Branch:** `feat/phase-04-grid-inputs` · **Commit:** `feat(ui): add spreadsheet grid and all input modules`

## Objective & prerequisites
Interactive data entry for all 10 input modules. Prereq: Phases 1, 2, 3.

## Files
`src/ui/components/{spreadsheet_grid,node_inspector}.py`, `src/ui/state/{app_state,undo}.py`, `src/ui/views/{project_setup_view,data_input_view,taxes_discount_view}.py`, `src/ui/dialogs/{project_manager_dialog,custom_node_dialog,loan_wizard_dialog,paste_tsv_dialog}.py`, nav tree CRUD in `nav_tree.py`.

## Requirements
- Grid: sticky item column/total row, tabular numerals, negatives in red, Persian/Latin digit input.
- TSV paste dialog + copy as TSV; fill right, production-only fill, growth %, interpolate, scale, clear.
- Undo/Redo (Ctrl+Z / Ctrl+Y).
- Tree CRUD: add, sub-group, rename, duplicate, reorder, toggle, delete; save as custom template.
- Node inspector per driver mode, currency, depreciation, life, fixed/variable %.
- All 10 input modules wired to the domain model; autosave to repository; dirty flag; project manager (create from template, open, import/export).
- WACC helper.

## Tests
Pure-logic tests for row tools, parsers, undo manager, tree CRUD (no Flet needed).

## DoD
- [ ] Full project creatable from any template in browser and persists after reload
- [ ] EN/FA + RTL verified; Rule 05 checks and web build pass; docs updated; STOP
