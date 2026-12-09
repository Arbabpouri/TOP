# Skill — Extending the Financial Engine

Use when adding a schedule, KPI, driver, or engine stage in `src/core/engine/`.

## Steps
1. **Spec first:** write the formula in `docs/unido_financial_methodology.md` (symbols, units, period indexing, edge cases).
2. **Domain:** add/extend typed models in `core/domain/` (pydantic v2, frozen where possible; no flet imports).
3. **Stage:** implement as a pure function `stage(inputs, ctx) -> StageResult` in its own module under `core/engine/`. No global state, no I/O, no randomness.
4. **Pipeline:** register the stage in the pipeline order (escalation → depreciation → operations → working capital → debt/overdraft → statements → DCF → economic → sensitivity). A stage may only read results of earlier stages.
5. **Output:** expose results as `ScheduleTable` (rows, per-period values, totals, row kind: input/calculated/total).
6. **Invariants:** re-run balance-sheet check; add a test for the new stage.
7. **Tests:** hand-computed expected values; edge cases (zeros, 1 period, 40 periods, no-IRR); run on all templates.
8. **Docs/Changelog:** update methodology doc and `CHANGELOG.md`.

## Patterns
- Period arrays are `list[float]` of length `n + m` (construction + production); index 0 = C1.
- Use `core/math/solvers.py` for NPV/IRR/MIRR/PMT/brentq; never import scipy/numpy.
- Return typed results (`SolverResult(value, converged, iterations)`) instead of raising for expected non-convergence.
