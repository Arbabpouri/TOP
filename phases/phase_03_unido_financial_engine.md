# Phase 3 — UNIDO Financial Engine

**Branch:** `feat/phase-03-unido-engine` · **Commit:** `feat(engine): add pure-Python UNIDO financial engine`

## Objective & prerequisites
Complete headless engine. Prereq: Phase 2 completed.

## Files
`src/core/math/solvers.py` (npv, irr, mirr, pmt, brentq, bisection/Newton fallback), `src/core/engine/{escalation,depreciation,drivers,operations,working_capital,debt,overdraft,tax,statements,dcf,economic,sensitivity,pipeline,errors}.py`, `docs/unido_financial_methodology.md` (complete formulas), tests.

## Requirements
- Escalation (constant/current), depreciation methods (SL, DB, DDB→SL switch, SYD, custom %), replacement cycles, salvage.
- 4 driver modes resolved to per-period amounts; fixed/variable split by capacity utilization.
- MDC working capital incl. terminal recovery.
- Multi-loan: disbursement, interest, fees, grace, equal principal / annuity / bullet / custom, IDC capitalize or expense.
- Auto-overdraft solver (residual < 1e-6, iteration cap) or liquidity-deficit warnings.
- P&L with tax holiday, loss carry-forward, brackets, investment credit, legal reserve, dividends.
- Balance sheet with `AccountingImbalanceError` (tolerance 1e-4).
- 11 `ScheduleTable` outputs; KPIs: NPV, IRR, MIRR, NPVR, BCR, paybacks, equity NPV/IRR, BEP, DSCR, ratios; economic ENPV/EIRR.
- Incremental (with/without) analysis for expansion projects.
- Sensitivity: 1D sweeps, switching values (brentq), 2D grid, scenarios.
- Performance < 50 ms (40-year horizon). No scipy/numpy.

## Tests
`test_solvers`, `test_unido_benchmark` (known UNIDO example, hand-verified), `test_balance_sheet`, `test_working_capital`, `test_debt_and_overdraft`, `test_incremental_expansion`, templates-run-through test. Coverage ≥ 90 % on `core/engine` and `core/math`.

## DoD
- [ ] Balance sheet balances for all templates and edge cases
- [ ] Benchmarks match; Rule 05 checks pass
- [ ] Methodology doc complete; CHANGELOG/tracker updated; STOP
