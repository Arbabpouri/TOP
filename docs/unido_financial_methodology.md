# UNIDO Financial Methodology

Binding mathematical and accounting specification for `src/core/math/` and `src/core/engine/` (UNIDO COMFAR III methodology).

## 1. Notation & Period Indexing
- Horizon: $T = n + m$ periods (`C1..Cn` construction indices $0 \dots n-1$, `P1..Pm` production indices $n \dots n+m-1$).
- $u_t \in [0, 1]$: capacity utilization in production period $t$.
- $e_k$: escalation rate in period $k$; $\tau$: corporate tax rate.
- All monetary values inside the engine are converted per-period to `reference_currency` via `fx_rate(currency, period)`.

## 2. Escalation & Drivers
- **Escalation (`src/core/engine/escalation.py`):**
  - Constant prices: $\text{Escalated}_t = \text{Base}_t$.
  - Current prices: $\text{Escalated}_t = \text{Base}_t \cdot \prod_{k=1}^{t}(1 + e_k)$.
- **Leaf drivers (`src/core/engine/drivers.py`):**
  - `direct`: explicit per-period base value.
  - `unit`: $\text{qty}_t \cdot \text{unit\_price} \cdot (1 + g_{\text{unit}})^{t-1}$ (unit escalation applied in current mode).
  - `percent`: $\text{ratio}_t \cdot \text{BaseRef}_t$ referencing an item ID or `capex.total` / `revenue.total` / `opex.total` (cycle-checked via `CircularReferenceError`).
  - `formula`: $A_t \cdot B_t \cdot C_t \cdot \text{multiplier}$.

## 3. Fixed Investment, Replacements & Depreciation (`depreciation.py`)
Each asset cohort placed at $t_0$ begins depreciating at $\text{dep\_start} = \max(t_0, n)$ over useful life $L$ with depreciable base $D = C (1 - s)$ where $s = \text{salvage\_value\_pct}$:
- `none`: $0$ (mandatory for `land`).
- `straight_line` (SL): $D / L$ per period for $L$ periods.
- `declining_balance` (DB): $\min(BV_t \cdot r,\ BV_t - C \cdot s)$.
- `ddb_to_sl`: DB with $r = 2/L$, switching to SL $(BV_t - C \cdot s) / L_{\text{rem}}$ once $\text{SL} \ge \text{DB}$.
- `sum_of_years_digits` (SYD): $D \cdot \frac{L - \text{age}}{L(L+1)/2}$.
- `custom`: $C \cdot r_{\text{age}}$ capped at remaining depreciable base $D$.
- **Replacement cycles:** if `replacement_cycle` $R > 0$ is set, replacement cohorts are added at $\text{dep\_start} + kR < T$ (escalated to period price level).

## 4. Operations (`operations.py`)
Production periods $t \ge n$ only (0 during construction):
- Revenue: $\text{Rev}_t = \text{FullCapRev}_t \cdot u_t$ (if `capacity_linked`, else full value).
- OpEx: $\text{Cost}_t = \text{FullCapCost}_t \cdot ((1 - v) + v \cdot u_t)$ where $v \in [0, 1]$ is `variable_share`.

## 5. Working Capital — MDC Method (`working_capital.py`)
- Coefficient of turnover: $\text{CoT} = 360 / \text{MDC}$ if $\text{MDC} > 0$ else $0$.
- Period balance: $\text{Balance}_t = \text{BaseFlow}_t / \text{CoT}$ ($0$ when $\text{CoT} = 0$, $0$ during construction unless custom).
- $\text{NWC}_t = \text{CA}_t - \text{CL}_t$; $\Delta\text{NWC}_t = \text{NWC}_t - \text{NWC}_{t-1}$ ($\text{NWC}_{-1} = 0$).
- Terminal recovery at horizon end: $+\text{NWC}_{T-1}$ when `recover_at_horizon_end` is enabled.

## 6. Financing, Debt Service & IDC (`debt.py`)
- Disbursement schedule $D_t$; interest on average period balance $\text{Opening}_t + 0.5 D_t$ (or opening balance for `annuity` via `pmt(r, nper, pv)`).
- Repayment types: `equal_principal`, `annuity`, `bullet`, and `custom`.
- Fees: `upfront_fee_rate * D_t` + `commitment_fee_rate * undrawn_t`.
- **IDC:** during construction ($t < n$), `idc_mode == "capitalize"` adds interest + fees to Fixed Assets (amortized SL over $\min(5, m)$ starting in $P_1$); otherwise expensed on P&L.

## 7. Auto-Overdraft Solver (`overdraft.py`)
For each period $t$, fixed-point iteration solves overdraft balance $\text{OD}_t$ so ending cash satisfies $\text{Cash}_t \ge \text{minimum\_cash\_balance}$ (up to `overdraft_limit`, emitting a liquidity deficit warning if capped):
- $\text{OD\_Interest}_t = 0.5(\text{OD}_{t-1} + \text{OD}_t) \cdot r_{\text{od}}$.
- Convergence tolerance: $|\text{OD}_t^{(k+1)} - \text{OD}_t^{(k)}| < 10^{-8}$ (stricter than $10^{-6}$ invariant), iteration cap `50`.

## 8. Taxation, Reserves & Dividends (`tax.py`)
Applied in strict order each period:
1. **Tax holiday:** corporate tax $= 0$ during first `tax_holiday_periods` production periods.
2. **Loss carry-forward:** negative EBT enters an expiring bucket (`period + loss_carry_forward_periods`); positive EBT consumes oldest unexpired buckets before taxation.
3. **Tax calculation:** progressive `brackets` if defined, else flat `corporate_tax_rate * taxable_income`.
4. **Investment tax credit:** `investment_tax_credit_rate * CapEx_t` added to credit pool, offsetting gross tax down to 0.
5. **Legal reserve:** $\min(\text{NetIncome}_t \cdot r_{\text{res}},\ \max(0,\ \text{PaidInCapital}_t \cdot r_{\text{cap}} - \text{LegalReserve}_{t-1}))$.
6. **Dividends:** `dividend_payout_ratio * (NetIncome_t - ReserveAdd_t)` capped at positive available retained earnings.

## 9. Balance Sheet Proof (`statements.py`)
In every period $t = 1 \dots T$:
- $\text{TotalAssets}_t = \text{Cash}_t + \text{CurrentAssets}_t + \text{NetFixedAssets}_t$
- $\text{TotalLiabilities}_t = \text{CurrentLiabilities}_t + \text{LongTermDebt}_t + \text{Overdraft}_t$
- $\text{TotalEquity}_t = \text{PaidInCapital}_t + \text{LegalReserve}_t + \text{RetainedEarnings}_t$
- Enforces $|\text{TotalAssets}_t - (\text{TotalLiabilities}_t + \text{TotalEquity}_t)| < 10^{-4}$; otherwise raises `AccountingImbalanceError(period, variance)`.

## 10. The 11 Output Schedules & KPIs (`statements.py`, `dcf.py`)
1. `total_investment` · 2. `operating_costs` · 3. `sales` · 4. `working_capital` · 5. `financing` · 6. `income_statement` · 7. `cash_flow_planning` · 8. `dcf_total_investment` (unlevered, discounted at $i_{\text{inv}}$ with unlevered tax and terminal NWC + salvage) · 9. `dcf_equity` (levered FCFE, discounted at $i_{\text{eq}}$) · 10. `balance_sheet` · 11. `ratios_break_even` (DSCR, Current Ratio, Debt/Equity, ROE, BEP).
- **WACC:** $\frac{E}{E+D} k_e + \frac{D}{E+D} k_d (1 - \tau)$.
- **DCF convention:** annual end-of-period discounting $(1+r)^{-t}$ for $t = 1 \dots T$.
- **KPIs & Solvers (`core/math/solvers.py`):** NPV, IRR (bracketed Brent + Newton fallback), MIRR, NPVR, BCR, Static & Dynamic Payback, Equity NPV/IRR, BEP utilization, min/avg DSCR.

## 11. Economic, Incremental & Sensitivity Analysis (`economic.py`, `pipeline.py`, `sensitivity.py`)
- **Economic (`ENPV`, `EIRR`):** applies item `shadow_factor`s, excludes taxes and financing transfers, discounts at `economic_discount_rate`.
- **Incremental (`run_incremental_analysis`):** evaluates `(With Project) - (Without Baseline)` cash flows and incremental KPIs for `expansion` projects.
- **Sensitivity:** 1D sweeps (`price`, `volume`, `capex`, `opex`, `discount_rate`, `fx`, `node:<id>`), Brent switching values (`NPV = target`), 2D grids, and multi-scenario evaluation.

_Completed in Phase 3._
