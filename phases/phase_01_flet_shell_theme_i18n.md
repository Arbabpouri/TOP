# Phase 1 — Flet Shell, Theme, i18n

**Branch:** `feat/phase-01-flet-shell` · **Commit:** `feat(ui): add Flet shell, COMFAR theme and EN/FA i18n`

## Objective & prerequisites
Runnable Flet web app shell. Prereq: Phase 0 completed.

## Files to create/modify
`src/main.py`, `src/ui/theme.py`, `src/ui/state/app_state.py` (minimal), `src/ui/components/{top_bar,mode_switcher,nav_tree,status_bar}.py`, `src/i18n/{manager.py,en.json,fa.json}`, `assets/fonts/Vazirmatn-*.ttf` (+ OFL license), `docs/architecture.md` update, tests below.

## Requirements
- Layout per blueprint: top bar, mode switcher (Data Input / Calculate / Results / Charts), collapsible tree panel (280 px) with status dots, main workspace placeholder, status bar.
- Light + Dark themes using tokens from rule 03.
- Live EN/FA toggle: `page.rtl`, Vazirmatn font, string swap, mirrored layout.
- Persian digit normalizer + display formatter; Jalali helper via `jdatetime`.
- Persist language/theme preference (`page.client_storage` on web).
- Responsive: drawer below 1024 px.
- App must run with `flet run --web` and build with `flet build web`.

## Tests
`tests/test_i18n_and_jalali.py`: key parity EN/FA, digit normalization (۱۲۳,۴۵۶ → 123456), Jalali conversion, missing-key fallback.

## DoD
- [ ] Shell runs in browser, both themes, both languages, RTL mirrored
- [ ] No hard-coded strings/colors
- [ ] Rule 05 checks pass; web build succeeds
- [ ] Docs/CHANGELOG/tracker updated; STOP
