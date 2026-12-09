# Phase 6 — Charts, Sensitivity, Risk

**Branch:** `feat/phase-06-charts-risk` · **Commit:** `feat(ui): add charts, sensitivity and scenario comparison`

## Prereq
Phases 3 and 5.

## Files
`src/core/export/svg_charts.py`, `src/ui/views/charts_view.py`, sensitivity/scenario UI.

## Requirements
- Spider diagram (−30…+30 %) for price, volume, CapEx, OpEx, discount rate, FX, any chosen node.
- Switching-values table (brentq).
- 2D heatmap (NPV/IRR) for any two variables.
- Break-even chart, cumulative cash flow & payback curve, CapEx/OpEx breakdown.
- Scenario manager: Base/Optimistic/Pessimistic/High Inflation/Custom, side-by-side.
- Pure-Python SVG + Flet native charts; Persian labels with Vazirmatn; no Matplotlib.

## Tests
SVG generator determinism/validity, sweep correctness, scenario override application.

## DoD
- [ ] Charts render in EN/FA on web; Rule 05 + web build pass; docs updated; STOP
