# Rule 02 — UNIDO Financial Invariants

1. **Balance Sheet Identity (every period t):**
   `|TotalAssets_t − (TotalLiabilities_t + TotalEquity_t)| < 1e-4`, else raise `AccountingImbalanceError(period, variance)`. Never silence, round away, or plug.
2. **Working Capital (MDC method):**
   `CoT = 360 / MDC` if `MDC > 0` else `0`; `Balance = BaseFlow / CoT` (0 when CoT = 0); `NWC = CA − CL`; `ΔNWC_t = NWC_t − NWC_{t−1}`; NWC recovered at end of horizon in DCF.
3. **DCF separation:**
   - *Total Investment (unlevered):* excludes financing flows, discounted at `i_inv`; tax computed on unlevered basis per methodology doc.
   - *Equity (levered):* includes loan flows, discounted at `i_eq`.
   Never mix the two.
4. **Escalation:** `Escalated_t = Base_t × Π_{k=1..t}(1+e_k)`; constant-price mode applies no escalation.
5. **Cost split:** `Cost_t = FullCapacityCost × ((1−v) + v·u_t)`, `v ∈ [0,1]`.
6. **Roots:** IRR/MIRR/switching values use the in-house pure-Python Brent solver with Newton/bisection fallback; solver failures return a typed result (`converged=False`), never a silent wrong number.
7. **Overdraft solver** converges until residual < 1e-6 with a max-iteration guard.
8. **Tax:** holiday, loss carry-forward, and legal reserve (cap on paid-in capital) applied in documented order (see `docs/unido_financial_methodology.md`).
9. **Determinism:** same input ⇒ bit-identical output across platforms; no randomness, no wall-clock dependence in `core/engine`.
10. Every formula change must update `docs/unido_financial_methodology.md` and add/adjust a test with a hand-verified expected value.
