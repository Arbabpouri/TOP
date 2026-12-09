# UNIDO Financial Methodology

> Skeleton created in Phase 0; completed in Phase 3. Formulas below are the binding specification.

## Notation
Periods `t = 1..n+m` (`C1..Cn` construction, `P1..Pm` production). `u_t` capacity utilization, `e_k` escalation, `τ` tax rate.

## Core formulas
- Escalation: `Escalated_t = Base_t · Π_{k=1..t}(1+e_k)`
- Cost: `Cost_t = FullCapacityCost · ((1−v) + v·u_t)`
- Working capital: `CoT = 360/MDC` (MDC>0 else 0); `Balance = BaseFlow/CoT`; `NWC = CA − CL`; `ΔNWC_t = NWC_t − NWC_{t−1}`; terminal recovery at end.
- WACC: `E/(E+D)·k_e + D/(E+D)·k_d·(1−τ)`
- Balance sheet: `|Assets_t − (Liabilities_t + Equity_t)| < 1e-4`

## Schedules
1 Total investment · 2 Operating costs · 3 Sales · 4 Net working capital · 5 Finance & debt service · 6 Income statement · 7 Cash flow for financial planning · 8 DCF total investment · 9 DCF equity · 10 Balance sheet · 11 Ratios & break-even.

## To be detailed in Phase 3
Depreciation methods, replacement cycles, IDC, loan repayment types, overdraft iteration, tax holiday/loss carry-forward ordering, legal reserve, MIRR, payback (static/dynamic), BCR, NPVR, shadow pricing (ENPV/EIRR), switching values, incremental analysis.
