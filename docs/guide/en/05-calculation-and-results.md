🌐 **English** · [فارسی (Persian)](../fa/05-calculation-and-results.md)

[← Previous: Data Input & Grid](04-data-input-and-grid.md) · [🏠 Guide Index](README.md) · **Page 5 of 7** · [Next: Charts & Risk →](06-charts-sensitivity-scenarios.md)

---

# Page 5 · Running Calculations, KPI Ribbon & 11+1 UNIDO Schedules

Click **Calculate** in the Mode Switcher (or **Recalculate** inside Results) to execute the pure-Python UNIDO COMFAR III financial & economic pipeline.

<p align="center">
  <img src="../../images/hero_results_en.png" alt="Results workspace with KPI Ribbon and Total Investment Schedule" width="880">
</p>

---

## 1. Price Basis & Analysis View Toggles

At the top of **Results & Financial Schedules**, switch instantaneously between analytical lenses:
- **Price Basis:** **Constant Prices** (real terms) vs. **Current (Escalated) Prices** (nominal escalated terms).
- **Analysis View:** **Financial** (market prices) vs. **Economic** (Shadow Price Factors applied across CapEx, OpEx, Revenues, and Working Capital).
- **Copy Schedule TSV:** Copies the currently selected schedule with headers and formatted values directly to your clipboard for Excel.

> [!NOTE]
> Whenever you modify an input parameter after running calculations, TOP marks the results as **Stale** and surfaces a warning banner with a one-click **Recalculate** action so you never misread outdated numbers.

---

## 2. KPI Summary Ribbon

The **KPI Ribbon** gives executives an immediate feasibility verdict:
- **Net Present Value (`NPV` / `ENPV`)** at your chosen investment discount rate (`i_inv`)
- **Internal Rate of Return (`IRR` / `EIRR`)** solved with TOP's pure-Python Brent/Newton/bisection solver
- **Equity IRR & Equity NPV** on levered shareholder cash flows (`i_eq`)
- **Payback Period** (both **Dynamic** discounted and **Static** undiscounted)
- **Break-Even Utilization (`BEP %`)** average across production periods
- **Min & Avg DSCR** (Debt Service Coverage Ratio)
- **Balance Sheet Verification Card:** Displays **Balance ✓** and the exact maximum period variance (must stay `< 1e-4` across all periods; otherwise an `AccountingImbalanceError` alert is raised).

---

## 3. All 11+1 UNIDO Output Schedules

Every schedule uses a sticky `Line Item` column, Gregorian or Jalali period headers, accounting negatives in red `(1,250.00)`, and your selected **Display Unit Scale**:

<p align="center">
  <img src="../../images/page_05_results_income_en.png" alt="Projected Income Statement schedule in Results View" width="880">
</p>

| # | Schedule | Key Contents |
|---|---|---|
| **1** | **Total Investment** | Fixed investment items, capitalized IDC, and annual increase in Net Working Capital. |
| **2** | **Operating Costs** | Raw materials, utilities, labor, maintenance, overhead, fixed vs. variable split, and depreciation. |
| **3** | **Production & Sales** | Resolved product/service revenue lines and total annual sales. |
| **4** | **Net Working Capital** | Current Assets (`AR`, `Inventory`, `Min Cash`), Current Liabilities (`AP`), `NWC`, and `ΔNWC`. |
| **5** | **Financing & Debt** | Equity injections, loan disbursements, principal repayments, interest, fees, and ending debt balances. |
| **6** | **Income Statement** | Sales Revenue, Cash OpEx, `EBITDA`, Depreciation, `EBIT`, Interest/Overdraft, Taxable Income, Corporate Tax, Net Profit, Legal Reserve, Dividends & Retained Earnings. |
| **7** | **Cash Flow Planning** | Total cash inflows vs. outflows, Short-Term Overdraft solver injections/repayments, and Ending Cash Balance. |
| **8** | **DCF — Total Investment** | Unlevered project cash flows with terminal NWC/salvage recovery, yielding `FNPV`, `FIRR`, and `MIRR`. |
| **9** | **DCF — Equity** | Levered equity cash flows (after debt service), yielding `Equity NPV` and `Equity IRR`. |
| **10** | **Balance Sheet** | Total Assets (`Cash + Current Assets + Net Fixed Assets`) vs. Liabilities + Equity (`Debt + Overdraft + Paid-in Capital + Legal Reserve + Retained Earnings`) + per-period Variance check. |
| **11** | **Ratios & BEP** | `DSCR`, `Current Ratio`, `Debt-to-Equity`, `ROE %`, and annual Break-Even Utilization %. |
| **12** | **Economic (`ENPV / EIRR`)** | Shadow-priced economic costs & benefits, Economic `ENPV`, `EIRR`, and Benefit-Cost Ratio (`B/C`). |

---

[← Previous: Data Input & Grid](04-data-input-and-grid.md) · [🏠 Guide Index](README.md) · **Page 5 of 7** · [Next: Charts & Risk →](06-charts-sensitivity-scenarios.md)
