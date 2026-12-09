# Phase 5 — Results, KPI Ribbon, Schedules

**Branch:** `feat/phase-05-results` · **Commit:** `feat(ui): add results view, KPI ribbon and 11 schedules`

## Prereq
Phases 3 and 4.

## Files
`src/ui/components/kpi_ribbon.py`, `src/ui/views/results_view.py`, Calculate-mode wiring in `app_state.py`, status-bar calc/balance indicators.

## Requirements
- Calculate action runs engine; shows calc state (up-to-date/stale).
- KPI ribbon: NPV, IRR, Equity IRR, Payback, BEP, DSCR, Balance ✓.
- Banners: balance error (with period/variance), liquidity deficit.
- Read-only formatted viewer for all 11 schedules, sticky headers, tabs.
- Toggles: Constant/Current prices, Financial/Economic.
- Copy any schedule as TSV.
- Unit scale and calendar (Gregorian/Jalali) respected.

## Tests
Formatting helpers, schedule-to-TSV, KPI view-model tests.

## DoD
- [ ] Results match engine output exactly; Rule 05 + web build pass; docs updated; STOP
