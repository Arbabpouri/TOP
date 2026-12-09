# ADR-002 — Pure-Python engine, no SciPy

**Status:** Accepted

**Context:** SciPy/NumPy bloat or break Pyodide bundles; results must be identical across platforms.
**Decision:** `core/engine` uses stdlib only, with an in-house Brent/bisection/Newton solver for IRR, MIRR and switching values.
**Consequences:** Small bundle, deterministic results, < 50 ms runs; we own and must test the solvers thoroughly.
